# Agent toolbox 2: a stack that can be asked, changed and taken back

**Status:** Proposal. Nothing in it is built into Strehl. Reviewed twice and revised; the reviewers
checked the revision, and their last changes were made as written.
**Date:** 2026-12-23. **Ledger row:** `agent-toolbox-2-design-2026-12-23`.
**Made from:** six design notes in [`agent-toolbox-2/`](agent-toolbox-2/), with their probes in
`experiments/agent-toolbox-2/`, and five probes of its own (`experiments/agent-toolbox-2/synthesis/`).
**Reviews:** [the owner's direction, novelty and
trust](../../experiments/agent-toolbox-2/review/intent.md) (I) and [the evidence and the
engineering](../../experiments/agent-toolbox-2/review/evidence.md) (E).
**Follows:** [the first proposal](2026-12-agent-toolbox.md). Section 11 says what stays of it.

## 1. For the owner

**What a session should be.** You pin a beetle. The agent does the rest it can, and asks for your hands
while they are still there.

1. **Draft.** Seven single frames, then a small picture of the finished plate. "The rear is cut, and six
   legs. A smaller magnification mends it. Nothing else needs you." You move, or tap *Leave it*.
2. **Last call.** One line: "After this I need nobody for 3 h 35 min." You go.
3. **Capture.** The agent should work inside limits you set beforehand, kept by the rig and not by the
   agent. It stops if the world is not as it expected.
4. **The hunt.** It should find places where no single photograph agrees with the picture, write a rule
   against the fault, and try it at the engine's speed (so far for three small kernels on one card).
5. **Develop.** It lifts the thorax, clears dust, frames three plates, draws if it sees fit in a version
   of its own. It changes what it likes, at once.
6. **You look.** Not at a list of 163 changes. You press **U** and the picture moves to the next place
   that changed and that you have not had on screen. **X** turns it down. "It went wrong here" (**W**)
   should bring back the change that did it, or the pair.
7. **Your answers stay.** Each place you judged is kept. The next engine is asked at all of them.
8. **The letter.** One picture, three lines, a few pins: "Here I would have asked. Changing it is free",
   or: *This needs one more frame while she still stands.*

**What you should always be able to do.** See who changed what, and why. Undo your own last act without
touching the agent's, and the reverse. Go back to *as I last approved it* with one key. Hold a place, so
that nothing later moves it. Break any rule yourself: rules bind the agent, not you.

**Your own agent is trusted.** You are never asked twice about it. Its rules run on your later stacks by
themselves. One exception is decision 8.

**What should change in the work.** Today an idea about the merge costs a build, a place in the queue
and a render. In the plan an idea of one kind, a rule that weighs today's evidence, is first tried from
a file, and only the good ones reach the device.

**What is honest to say now.** The parts were tried alone, on one to seven subjects, mostly by the
people who designed them. No part has been joined to another. No person has used any of it. An agent can
already start a capture, switch an outlet, and compact a capture for good, with no limit and no name on
the request. So limits come first.

### The decisions only you can make

| | Question | My answer |
| --- | --- | --- |
| 1 | May Strehl keep a second file of about 2 to 5 GB beside a picture, so that other rules can be asked later? You set a ceiling for all of them; the oldest go first. It can be made again while the RAWs are kept. | **Yes** |
| 2 | Before every long capture, must a draft of the plate have been looked at, by you or by the agent? | **Yes** |
| 3 | May the agent draw without being asked, always in a separate, marked version? The photographic one stays as it is and is what exports by default. | **Yes** |
| 4 | Anatomy that no plane shows: only in a plate you have named *artistic*? | **Yes** |
| 5 | Should an exported picture carry the captured pixels beneath its edits: *Drawn* places only, *All*, or *None*? *All* would also give away what you healed out. | **Drawn** |
| 6 | May the agent run the rig alone, inside limits you set beforehand? | **Yes** |
| 7 | May a picture be exported with changes you have not seen, if the file says so? | **Yes** |
| 8 | After your agent has read a stranger's stack, does a *program* it writes wait for one yes? A stranger's note can talk it into writing something harmful. | **Yes** |
| 9 | May the agent's own rule run inside the merge, at one point only, once a test has shown that it is as fast and as exact as the engine? This was refused once. | **Yes** |
| 10 | Half an hour of your eyes, once, to test the walk with **U** against a list? | **Yes** |

Not a decision, but a duty: patents near the walk and near light passes must be read by someone
competent before either ships (section 6).

## 2. The design as one thing

From here on *he* is the owner.

### One principle

**What can be undone is never blocked. What cannot be undone is asked first, or done inside limits set
beforehand.**

A pixel, a rule, a recipe, a kernel, a drawn patch in its own version: the agent just changes it. A
brittle leg, a lamp, a file that leaves the PC, a stranger's program, a deletion: these wait for a
person, or for limits that a person set before. Freedom is only as wide as undo is good. Today the
second half is a sentence and not a property. The control interface already lets an agent start a
capture, search the lens's whole travel, set the lamp, enable a hold on an outlet, and run the lossy
compaction with `apply` (VERIFIED, `agent-interface.rs`; I). So the limits are step 1.

### One loop

```text
  stage --- ask ----+                                    +--> the picture, with its account
    |               |                                    |
  frames --> kept planes --> the doubt map --> a place --+--> you look, or say "that is wrong"
                  ^          and receipts        |                        |
                  |                              v                        v
                  |                         a patch  <--- found from --- a case
                  |                              |                        |
                  +----- asked of every stack ---+--- watched on the next animal --> wider use --> others
```

1. **The history** makes every change separable, so the agent may act without asking.
2. Then there are hundreds of changes. So review is **looking at places**, and the program must know
   what has been on the screen.
3. A look ends in a click, kept as a **case**: this place, these planes, this is right. No program could
   have made it.
4. The **kept planes** answer a case again cheaply, for this stack and past ones. They also say where to
   look before anyone has clicked: the **doubt map**.
5. A rule that answers the case becomes a **patch**: one text, both folds, off without a trace.
6. On his own stacks a patch runs at once, with its score beside it. For wider use the score has to be
   good.
7. Where the kept planes hold no answer, there was no such photograph. Then the loop leaves the computer
   and becomes an **ask** to the person at the stage, with a picture of what it buys.

### One word for each thing

| Word here | What it is | In the notes |
| --- | --- | --- |
| **history**, **entry** | Every change of a photograph, with hand, reason, measure, way back | ledger |
| **kept planes** | At each place, every plane that a rule could elect if it weighs today's evidence, tempered by contrast | undecided master, front, digest |
| **the bench** | One process that owns an open stack. Desktop and agents are equal clients | `strehl hold`, workbench, `strehl-lab` |
| **case** | A place, the few planes that still show it, what is right, who said so | standing question, verdict, capsule, counterexample |
| **patch**, **socket** | A kernel at a named point of the engine or of Develop | the same |
| **recording** | A kernel as a list of steps: data, with no files and no calls | trace, graph |
| **scope** | How far a patch or edit applies, from one place to everyone | the same |
| **watch** | A patch's score on animals nobody chose it on | shadow, standing prediction |
| **limit** | A checked statement that the agent's entries keep: "the ground is exact black" | contract, rule, hold |
| **mandate** | What the agent may do at the rig, for how long, kept by the host | the same |
| **hold** | The finished pixels of a place, kept against all later change | hold here |
| **account** | Who put the light into a pixel, and who had a vote | class, shares, dye |
| **ask** | A request to a person, with a picture of its result and a meter | the same |

### The parts

**History** (note: ledger). Every change is one line in `X.strehl-history.jsonl`: who, why, which
fields, which tiles, how much light moved, what would show it wrong. Fields keep the list of their
writes, so any entry can be switched off without a merge. Today's recipe file is still written
unchanged, so an older Strehl keeps working. 10,000 entries are 5.8 MB and read in 20 ms (MEASURED, H).
Before an entry lands, the program takes it off again and compares: undo is rehearsed. After an approval
older entries fold into one row a session. Nothing is thrown away. The agent may keep two or three whole
interpretations alive, and he may take the head from one and the ground from another.

Two parts are not obvious. **The agent nudges, it does not set**, so two hands on one slider can be
taken apart. **A measurement is an entry.** Relief, Adaptive and the ground key read the whole picture
to find their numbers. One dust dot cleared on one beetle moved half of all pixels a little, since
Relief measured again (49.8 and 66.9 % on two masters; 0 with Relief off; MEASURED, H). So such numbers
are written down once and stay, until someone asks for a new measurement. That is one visible entry.

![Develop with the Changes tab, a sketch](../../experiments/agent-toolbox-2/ledger/mockups/changes.png)

*A mock-up; every number is invented. The mock-ups of this proposal are sketches by six hands. The
product's own typeface, colours and station names would be used, amber would mean one thing, and the
small boxes would be off until he walks. The keys are the ones below, not those in the sketch, and an
antenna tip that no plane shows would stand in an artistic plate.*

**Seeing. No person has tried this walk.** A tile counts as seen when it was on the screen at full size,
settled, since its last change, and a hand touched mouse or keyboard since it appeared. That says "it
was on the screen". It is never called "checked". Three rules for hundreds of changes:

- **A change of a place** makes its tiles unseen. **U** walks them. Changes come as kinds, and each kind
  shows the one that moved most, a typical one and **the oddest**, where one bad change hides among 163
  good ones.
- **A change of the whole picture** is judged at the size of the screen and at five places at full size,
  which the program picks: where it moved most, where it moved oddest, and three by lot. It does not
  make every tile unseen. Else one touch of a slider would ask for 64 screens (DERIVED, I).
- **"As I last approved it"** is one key away, and an export says how many changes nobody has seen. It
  blocks nothing.

These keys are free today (VERIFIED: no part of the desktop reads them, **\\** apart). **N** stays the
Note tool and **B** the depth brush.

| Key | Does |
| --- | --- |
| **U** | The next place that is unseen |
| **\\** | Before and after, as today; held on a walked place, that place without its last change |
| **D**, **Q** | *Done*: I approve it as it is now. *Q* held: as I last approved it |
| **X**, **H** | Turn down, remembered with its reason. Hold this place |
| **W** | "It went wrong here": brings back the change that did it, or the pair |

**W** looks up which entries touched the place and tries the picture without each (30 to 50 ms each, by
the note). If no single one explains the fault, it searches by halves for two that harm only together.
More than two it may not find, and it says so. A blind mode mixes in equal pairs and planted faults, and
tells him his own score.

**Kept planes** (note: substrate). A render reads every plane, decides, and forgets. In the plan it
leaves behind what it decided from: at each place and level the planes that no other plane beats by
three times the evidence at no less contrast. **They answer for a rule that weighs today's evidence,
tempered by contrast**, over the whole picture, without RAWs or engine. Any other rule goes to a region
refold. They may propose a rule and may not clear one. Section 3.1 has figures and limits. From the same
file come:

- **the receipt**: how many DN each plane and level put into a place, adding up to the pixel (to 0.001
  DN at nine places; MEASURED, S). It found that four of seven known places look right today only since
  a clamp catches a sum below zero;
- **the rule from one click, with its bill**: "a floor of 1.5 % gives this place to plane 99, and would
  move 22 % of the picture. Here are ten places it helps and ten it might harm";
- **past stacks as witnesses**: 50 stacks are 80 to 250 GB (DERIVED, E), under the ceiling he sets,
  oldest dropped first. A dropped file can be made again while the RAWs are kept.

**The doubt map** (note: lab). A true place has an alibi: one captured plane shows both its light and
its detail. Haze has none: its detail is from plane 76 and its light from plane 2. White means that no
single photograph explains the place. Read strictly, without the sharp plane and its neighbours, it
ranked wrong blocks above right ones with a score of 0.88 and 0.78 of 1 on one beetle and 0.78 and 0.77
on another (MEASURED, B, this note). "Is something bright within six blocks?" scores 0.71, 0.52, 0.72
and 0.66 on the same blocks (MEASURED, E). The first figures of the note, 0.96 to 0.99, are nearly all
built in: a map that knows only the sharp plane scores 1.00. **The map is for finding places, and for
nothing else.** Two depths in one block are white too.

**The bench for experiments** (note: lab). An experiment is one file: question, arms, subjects, judges,
pass lines. The bench tries the judges on wrong pictures first, adds the placebo, pins what the arms
must have in common, freezes the lines, shares equal runs between lanes, and writes the record.
**Salt**: it hides faults of known size in what an agent looks at, so that "nothing seen" comes with a
number.

**Patches** (note: kernels). A kernel is a plain Rust function over a type it knows nothing about. Run
with numbers it is the processor's fold. Run with a recorder it becomes a **recording**, from which the
shader is printed. Run with other types it says what it reads, what it costs, which tests it lacks, and
whose light it passes on. 0 of 361,304,064 values differed from the engine, and on the device it ran at
1.051 against 1.044 ms (MEASURED on a busy PC, K). That is three kernels that read one place each, on
one card. The empty socket has the same hash as no socket. A recording needs no compiler and costs 1.0
to 1.5 times the engine's time at 16 threads (MEASURED, K). There are two sockets in this plan: one for
evidence in the merge, one in Develop for the agent's own operator.

![Last call, a sketch](../../experiments/agent-toolbox-2/director/last-call.jpg)

*The stage (note: director): a draft, a rehearsed ask, a last call. A mock-up over a real draft. "Stage"
is not a station of the product; this page would open in Capture.*

**The rehearsed ask.** Before the agent asks for a turn of the subject, it shows from the scout frames
what the turn would buy. On one beetle a turn of about 12 degrees would take a third off the depth (107
planes to about 71). On the second it would gain 1 %, so it asks for nothing (computed from the surveys;
no turn was made, R).

### The bench, and why nothing gets slower

`strehl hold <stack>` owns the open files and shares them as named, read-only memory. An agent may take
a private copy and write into it with its own code (0.1 ms to open, an edit of 512 x 512 values 2.6 ms;
MEASURED, S). Each answer states how far down it came from:

| Level | Question | Read from | Time |
| --- | --- | --- | --- |
| 0 | What is here, who made it, was it clamped | kept planes | milliseconds (DERIVED, S) |
| 1 | Another rule of the family, on screen | kept planes | about 40 ms a view (DERIVED, S) |
| 2 | The same over the whole picture; all stacks | kept planes | about 1 s; about a minute and the reading (DERIVED, S) |
| 3 | The exact answer for a region; any other rule | a region's planes on the device | 0.18 s at 512 places a side once loaded, 5 to 6 s to load (first proposal) |
| 4 | Another placement, gather or noise model; anything that ships | a render | 57 to 91 s (first proposal) |
| 5 | Light that was never captured | a person or the rig | minutes |

With no agent at work there is no bench, no kept file and no history beyond his own edits. Rule 51 holds
for each part. The bench uses the processor and stops while a render runs.

## 3. The conflicts, settled

The notes disagree in six places. The sixth is about the project's own rules, and section 9 has it. For
the others: what decides, and whether that was a **probe** or an **argument**. Tables are in
`experiments/agent-toolbox-2/synthesis/tables/` and, for E, in
`experiments/agent-toolbox-2/review/evidence/tables/`. One run each.

**Three floors.** The notes say "the contrast floor" of three different rules. Here each has its name.

| Name | Contrast is taken from | It acts on |
| --- | --- | --- |
| **pooled floor** (kernels) | the evidence pooled down to each level | today's evidence, levels 0 to 3 |
| **fine floor** (substrate, and 3.1) | the finest detail | today's evidence, every level |
| **haze floor** (the haze review, now in a lane) | the finest detail, under 4 % none, over 8 % all | the haze rule's evidence |

### 3.1 Can another rule be answered after the fold? (probe)

Substrate kept planes by a ratio. Kernels kept the strongest 8 or 16, found that wrong, and concluded
that nothing kept from a fold can answer. This probe ran both ways of keeping in one fold, on crops of
five other stacks, four green sites, before the restoration (`front-probe`; MEASURED). *Off*: over 1 DN
and over 1 % from the same rule decided with every plane.

| Animal, planes | The fine floor moves | Off, 16 strongest | **Off, ratio 3** | The haze rule moves | Off, 16 strongest | **Off, ratio 3** | Entries a merge px: 16 strongest, ratio 3 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Dragonfly, 151 | 40 % | 12.0 % | **0.071 %** | 50 % | 15.3 % | **0.124 %** | 19.3, 19.6 |
| Beetle, 107 | 19 % | 4.9 % | **0.003 %** | 14 % | 4.2 % | **0.002 %** | 12.2, 6.6 |
| Weevil, 199 | 16 % | 4.3 % | **0.001 %** | 17 % | 3.5 % | **0.001 %** | 21.5, 18.7 |
| Scarab, 135 | 45 % | 15.6 % | **0.001 %** | 50 % | 17.7 % | **0.007 %** | 21.3, 20.6 |
| Close-up, 64 | 16 % | 3.8 % | **0.000 %** | 39 % | 2.9 % | **0.000 %** | 21.0, 17.9 |

The line written before the run was 0.5 %. The ratio passes, the strongest 16 fail everywhere in about
the same room. By a stricter count, over 1 DN alone, the ratio is off at up to 1.1 % for these rules on
these five crops, and at up to 2.8 % on the review's fifteen (E). **It matters which planes are kept,
not how many.**

The review ran the same fold on ten more crops, among them two new animals, and with more rules
(MEASURED, E):

| Rule | Most off, of 15 crops | Crops over the line |
| --- | --- | --- |
| Fine floor; haze rule; haze rule with its floor | 0.164; 0.131; 0.112 % | 0; 0; 0 |
| Contrast alone decides; evidence smoothed over 5 x 5 places; evidence of the level alone, not pooled | 6.1; 11.4; 10.0 % | 15; 15; 14 |
| Exponent halved; gate half as high | 7.4; 8.5 % | 9; 6 |
| Evidence averaged with the planes beside; finer levels counted alike | 3.2; 3.5 % | 6; 3 |

So the promise is narrow, and it is kept:

- **For** a rule that weighs today's evidence, tempered by contrast. Rules on contrast alone, on
  smoothed evidence, on evidence made another way, or with a lower gate or a gentler exponent are off at
  up to 11 %. The bench must know a rule's kind and send those to the refold.
- Where the rule itself acts, at most 0.34 % of the values are wrong by over a tenth of what it did
  (MEASURED, E). The worst single place is 502 DN off, on the dragonfly.
- **A margin of 320 px of the merge grid** (640 picture px) round every place it answers. On the
  close-up today's rule was off from the device at 0.37 % of values, and at 13.8 % by "over 1 DN" alone.
  That is the edge of the crop: nothing is over 1 DN from 320 px inwards (greatest 0.28 DN; MEASURED,
  E). In my first run small crops had also lost a level that the whole picture has. The control found
  it, and the table is from the repaired run. The kernels note's crops of 896 px have that fault still;
  it changes none of its verdicts (E).
- **Two bytes for contrast and for fine evidence.** With one byte, as the size was first worked out, the
  fine floor is off at 1.3 % on the dragonfly and 0.6 % on the scarab, over the line. With two it is
  0.08 and 0.001 % (MEASURED, E).
- **Size:** about 2 to 5 GB packed, 3 to 10 plain, for a whole picture with all twelve sites (DERIVED,
  E; the packing was measured on one beetle).
- It ends at the fold. **The bench may propose and may not clear.** For the haze rule on four subjects
  the fold showed 97 % of the finished gains in detail and 22 % of the finished harms; in light 98 and
  29 % (MEASURED, E).

So each has one job:

| | For | Never for |
| --- | --- | --- |
| **Kept planes** | Finding a rule of this kind: over a whole picture, over past stacks, with no device and no RAWs | Clearing a rule; making a pixel that ships |
| **Refold of a region** | The exact answer; any other rule; the slider in his hand, about five pictures a second (DERIVED, K) | Searching a library |
| **The strongest few** | Explaining one place in words | Deciding anything |
| **A render** | The picture, and its harms | Asking questions |

### 3.2 What is the truth? (probe)

A single sharp plane is the best witness of its place and not the truth. On a third and a quarter of the
textured blocks of two passes it does not agree with itself (MEASURED, B). Worse, any judge built on
closeness to it crowns the **copy**: each block cut from its sharpest plane, an arg-max that this
project refuses as a merge.

The probe let 14 false pictures and two honest rules stand for election, on two beetles and four
rectangles (`ballot.py`; MEASURED). Voters who like closeness to the sharp plane elect the copy at 100 %
of blocks. With the doubt map as the judge the copy still wins 94 to 100 %, and *a wrong plane taken
whole* 100 %.

**Admission catches a bare copy and gross faults. It is a first sieve, not a gate.** Its two lines are
both read where today's picture is already right: the detail error may not rise by a tenth, and the
picture may not lie nearer to one noisy plane than half of that plane's noise. 13 of the 14 impostors
fail on all four rectangles. But the lines were chosen by the lab on the same 14 impostors and the same
rectangles, so that is not a blind result. The review found what passes it on all four (MEASURED, E):

- **the mean of the three planes round the sharpest**, a hard selector whose seams are 1.22 times the
  steps elsewhere on one rectangle and 1.03 to 1.08 on the other three, elected at 91 to 100 % of
  blocks;
- **a hedge**: 0.6 of today's picture and 0.4 of the bare copy;
- and, tried on fewer places, a mean of all planes on bare skin with soft borders. **It cannot see bare
  skin, and it cannot see colour**, since it reads textured blocks and the mean of four green sites. The
  haze rule passes on the rectangle where its review found five false patches on bare skin. Three cures
  to try, none tried yet: a rule must *be* a weight for each plane and level, so that a picture made of
  blocks cannot be entered; a line for seams; a line for bare blocks against the planes near the skin's
  own depth.

**And it is not enough against harm.** On kernels' seven regions it refuses the pooled floor on the
scarab, where that floor harms (error on healthy skin times 1.34), and lets it pass on the weevil
(1.08), where it also harms (`floor-admission.py`; MEASURED). The fine floor of the table in 3.1 is
another rule: it helps both animals and is refused on the close-up (1.21; MEASURED, E). An election
among a stack's own places helped the pooled floor on the weevil and the scarab, but its judge was also
its voter. Elections stay on paper until stacks nobody has used have been tried.

So the design is a **court with an order**, and no number called "truth":

1. **Admission**: a first sieve, not a gate. It throws out the bare copy and gross faults, and says what
   it did not look at.
2. **The bill**, scored by a witness that the rule does not feed. A rule that likes contrast may not be
   scored by contrast alone.
3. **The finished picture**: restored, at native size, at places where the rule acts most, at the
   oddest, and on bare skin. This is where harms show.
4. **The person.** His click is a case.
5. **The next animal**, by the watch. No subject that a choice was made on may decide its scope.

**The doubt map from the kept planes.** The map needs every plane, which would mean reading 32 GB again
after each render. Asked of the kept planes only, in its easy form, it ranks as well (0.96 to 0.99
against 0.96 to 0.99). In the strict form it falls on the second beetle to 0.63 and 0.68 from 0.78 and
0.77 (`alibi-from-front.py`; MEASURED). That is no better than asking whether something bright is near
(0.72 and 0.66; E). One of its holes closes: a bad plane taken whole loses its alibi among the kept
planes. The copy keeps it.

### 3.3 The seeds that died, and what replaces each (probes of the notes)

| Seed | Why it died | In its place |
| --- | --- | --- |
| A doubt map from a family of rules | It finds only what a member already suspects: 0.81 and 0.70 before haze was known, no better than "is something bright near?" by the note's own form of it (0.86, 0.87). MEASURED, B | **Ask the frames**: the alibi, for finding places |
| The fold elects light like focus; glare is chosen away | Contour lines, and a picture that no lamp gives. On a metal-like shell the glare *is* the colour. ARGUED, D | **Choose the light before the frame**, from the shape |
| Counterfactuals from the strongest few planes | Section 3.1 | **Kept planes** for search, **refold** for the exact answer |
| A new array language | A parser, an editor and teachers, for nothing. ARGUED, K | **Plain Rust over an unknown type** |
| Changes sorted by size; bisect as main tool | Size finds the large, not the wrong. ARGUED, H | **Unseen first, the oddest of a kind**; the index names the entry for **W** |
| A guard fitted on one animal carries to the next | Failed on 4 of 6 trials; the best guard was an exposure. MEASURED, K | **Carry the judge and the cases**, not the number |
| Glare parted "by physics" | Needs two polariser states and a skin that scatters. ARGUED, D | A test of four frames first |
| "The picture must look as it did" as the test of a new engine | It fires at 40 to 100 % of places. MEASURED, H | Equal hash first; else **which of the two he chose is it nearer to?** (UNVERIFIED) |

### 3.4 Rules for whom? (argument)

**Limits** are about one photograph or one session at the rig. **Gates** are only for wider use: a
default for everyone, or an offer to others. On his own PC his own agent meets no gate, with the one
exception of section 7.

| Act | His agent | He |
| --- | --- | --- |
| Uses a patch, a tool or its own code on this photograph | Free. No gate, no question | Free |
| Lets a patch act on his later stacks | **Free, on by itself**, shown as the first entry of the new stack, with the watch's score beside it. One key turns it off, here or everywhere | Free |
| Draws | Free, in a marked version of its own (3.5) | Free |
| Breaks a limit he set on this photograph | Lands *off*, with the number. It may argue once, with a picture | Lands. The limit is marked "set aside here" |
| Makes it a default for everyone | Admission, finished pictures, a new subject, an independent reviewer, equal bits, rules 51 and 57 | The same, since others will rely on it |
| Moves, lights, switches, deletes, sends | Within the session's mandate, kept **by the host**, not by the agent | Free. The caps of the existing hold programs stay as they are |

Limits can come from him without being written: after a few refusals the agent asks "You turned down
three that dimmed glints by over 5 %. Make it a limit?"

### 3.5 What is honest? (probe on the arithmetic, argument for the rest)

**The account.** The same kernel text is read once more, with a value that carries its light *and* the
part of it that each source put in: captured, set to black, taken from elsewhere, other light, drawn,
added. It also carries **who had a vote**: light that went into a weight or a choice and shows in no
part.

- **Parts** pass through a resize with the size of each weight.
- **The operation**: only sums with factors of 0 or more (*chosen*), something subtracted (*mixed*), a
  number of light from nowhere (*added*). The total of the factors goes with it.
- **The vote** closes the gap between the two. Relief is "chosen" by its text and no drawn light shows
  outside the patch, yet a drawn patch moves its neighbours through the measurement.
- **The dye** checks it. Change the light of one source, run again. Every pixel that moves must carry a
  part or a vote of that source.

Tried as one small type on eight kernels and a made picture (`shares.py`; MEASURED, arithmetic only): no
pixel moved without an account in seven kernels, and the eighth, which hides a vote on purpose, was
caught at 64,960 pixels. With Relief measuring everything, 576 drawn pixels moved 2,271. Told to leave
drawn pixels out, 576. Hence the rule **drawn pixels never vote**. **One dye misses a vote that acts by
a limit.** The review lifted a whole picture when its brightest pixel passed a value: the probe's dye
left 0 pixels unaccounted, three times the light 64,960 (MEASURED, E). This engine votes by gates,
clamps and greatest values. So the test uses several strengths, up and down, chosen to cross each limit
in the kernel's text.

**Drawing is free, and never in disguise.** The agent draws when it sees fit, always in a separate
version with a name and a mark. The photographic version beside it is not touched and remains what
exports by default.

- **The jury** says how far a drawn patch agrees with the camera. Blur it to each plane by the measured
  disc law and compare with what each plane captured. One plane that disagrees by more than its noise
  says so. It can report "measured down to 40 px, drawn below". A patch it refuses may still stand in an
  artistic plate.
- **The marking** is for people. At plate size nothing shows. At full size a drawn area carries a fine
  ruling, as restorers of paintings do. A small hatched square stands beside the scale bar while
  anything in the plate is drawn.
- **The way back** is the underlay: the exported file holds the captured pixels beneath, 733 kB for 40
  heals in a file of 26 MB, and two AVIF decoders gave the same picture as before (MEASURED, H).

**Out of the door:** the history signs the account. The export resizes it with the picture, writes map
and underlay in Strehl's own box, writes outline, actions and source type as Content Credentials for
readers that exist, prints the square, and adds one line: "Drawn: 1 place. 12 changes nobody has seen."
A trained model cannot be read as a kernel, so all it makes counts as *drawn* until shown otherwise.

## 4. What the lanes would look like on it

### One rule, from the hunt to a finished plate and to others

The haze rule is the first case, since it is in lanes now. With its floor it is built in both folds,
equal in bits by the lane's own tests, and off by default (`impl/qf-hazefloor`; its review is
allocated). Commands below are proposals.

- **Hunt.** `strehl hunt <stack>`. The bench reads the doubt map, joins white blocks to places, and
  shows each at four times its size, salted. At native size one agent's eye found 6 of 18 planted lines
  and at four times 17 of 18 (MEASURED on one judge, B; size and crowding changed together). The record
  says how many of the planted faults were found in the same look.
- **Ask the place, then try.** `strehl why 4431,3248` gives the receipt: planes 50 to 79 give -380 DN,
  110 to 119 +193, and the clamp lifts -106 to 24 (MEASURED, S). That is the older fault that the rule
  later uncovered. The agent writes the rule as a line for the kept planes, then as a patch. The bill
  comes back with the best and worst ten places.
- **Trial.** One file names the question, the arms, the subjects (some of them sealed), the judges, the
  pass lines, and what clears the rule: a finished picture, restored, at native size. The bench refuses
  the lane's first judge, "texture kept", before the first run: it calls evidence from 40 planes away an
  improvement (0.70 against 0.40; MEASURED, B).

**What the bench would have shown here, and what it could not.**

| | |
| --- | --- |
| Shown from kept planes | The gain: with and without its floor the rule is answered on 15 crops of seven animals by the exact rule and not the product's slots, with at most 0.13 % off, and 3 of about 5,000 verdicts turned (MEASURED, E). 97 % of the finished gains in detail (the rule without its floor). The beetle with the false patches is not among the seven |
| **Not shown** | Most harms. Of the blocks that are worse in the finished picture the fold showed 22 % in detail and 29 % in light (MEASURED, E; few blocks, one rule). The false patches on bare skin pass the admission test |
| So | The bench would have brought the rule to a plate sooner. It would not have brought it to a default |

**Build.** The patch goes into its socket. The bench prints class, cost, equal bits on both folds, and
the broken copies its tests miss. In the photograph it is on at once, and on his next stacks too.

**Review.** A second agent gets patch, question and sealed data, not the claim, and writes its own
answer first. Now and then the bench gives it a broken patch, and a review that passes that is void.

**Promotion.** On each new animal the patch is scored, on or off. It stakes 0.6 of its score on its own
prediction: a pass multiplies the score by 1.6, a failure by 0.4. The first draft staked 0.9 (1.9 and
0.1). Exact chances, if animals are independent (`stake.py`, after the review's method; DERIVED):

| Right on | Stake 0.9: reaches 20 within 10, 20, 50 animals | **Stake 0.6** |
| --- | --- | --- |
| 50 % | 4, 4, 4 % | 1, 3, 4 % |
| 80 % | 46, 61, 78 % | **40, 73, 98 %** |
| 90 % | 78, 93, 99 % | 75, 97, 100 % |
| 95 % | 93, 99, 100 % | 92, 100, 100 % |

A lower stake forgives: with 0.9 a rule right on 70 % of animals sinks on average, with 0.6 it still
climbs. But it saves no time within ten animals. **So a patch may also be offered for a kind of place**,
and not for a whole animal: "glint rings on smooth, metal-like shells". The kind is written before the
animal is seen, by a test the program can read. A rule that is right on four animals in five is often
right on nearly all places of its kind, and then the last row of the table is its row (ARGUED). One
animal still counts as one draw, however many places it has. Over 3 the agent may show him the score.
Over 20 it may offer the patch to others. His own stacks wait for neither. On the Sternocera all five
false green patches stood in the worst 8 % of the doubt map (MEASURED, B). The score would have shown
them in the hour that animal landed (ARGUED). The failed places become cases.

**Upstream.** The agent speaks once, when the score passes 20, or when a case shows a fault of the
shipped engine:

> "On smooth shells this helped on seven animals and harmed none. On rough ones it harms, so it is
> offered for smooth shells only. Look?"

Behind it lie the patch with its tests, the cases cut small and shown to him as the exact pixels that
would leave, the record with its failures, a review by an agent that did not write it, a scan for paths,
serials, places and names, the statement that no forbidden source was opened, and the licence. He
presses *Send* or *No*. A no is kept. At the other end the project's bench runs the cases, then scores
the patch on its own animals. **He offers evidence with the code, so a maintainer can check it without
trusting him.**

### Four lanes, replayed on paper (note: lab, section 11)

| Lane | Typed | Caught earlier | Not caught |
| --- | --- | --- | --- |
| `qf-hazerule` | the trial above; `why`, `graft levels` | The judge that praised a wrong depth; a missed line from a rounded number; the false patches, on the next animal | The base weighed twice: only a reader of the code saw it |
| `qf-darkskin` | `trial size-rule where seen:3, sealed:3 kind=close-up,wings` | "Fitted, 8 of 8" printed at the start; a ground check that began 96 px from the animal | That skin and gap can have equal size. A new animal showed it |
| `qf-sternocera`, stage C | `dose step 8 24 48 96 on pass:B` | "13 %" that was one arm's placement; arms restored by unequal amounts | That the subject was shallower than planned. **The draft** catches that (director) |
| `qf-hotsites` | `trial hot-sites arms default, patch witness pass:B dark:day0` | A second render that differed from the first; a cost line that left out 267 groups | A wrong reading of "blacker ground" |

Of 24 confessed errors, 14 would have been caught earlier, 4 in part, 6 not (ARGUED, by the note's
author). The six needed someone to doubt the *question*. Over five lanes' ledgers 60 % of 1,106 minutes
was waiting for the device with nothing running (MEASURED, B). Questions answered from kept planes need
no device. How much of the 60 % that removes is not known.

**What else moves over.** A hunt's places, a review's crops, a lane's confessed faults: all are cases.
Four cases met nine settings of a rule in one second (MEASURED, B). A case is 0.7 to 18 MB where a stack
is 32 GB.

## 5. Develop: what the agent can do to a picture

The agent may use any tool, or write its own. *Class* is what a pixel counts as afterwards. **tone**:
the captured light, brighter, darker, smoother or in another colour by a stated sum. **chosen**: other
captured planes of the same place. **elsewhere**: light from another place of the picture. **black**:
set to exact black. **moved**: captured light at another place than it was seen. **drawn**: light no
camera caught. **none**: no pixel changed.

*Today*: **agent** means the agent can already drive it through the control interface (VERIFIED,
`agent-interface.rs`: `set_develop`, `set_adjustments`, `adaptive_develop`, `set_relief`, `set_plate`,
`place_plate`, `clear_ground_spot`, `import_preset`, `save_edit_version`, `export`; the depth brush as a
region with a `source_range` and a restack). *Step* is the step of section 8 that builds it. *built*
means that it exists. What the new tools do for a picture is ARGUED unless a figure is given.

| Tool | What it does for the picture | Class | Today | Step |
| --- | --- | --- | --- | --- |
| *Its own operator* | | | | |
| **The Develop socket** | Whatever the agent can write, first as plain Rust on the processor, with a hash. It joins the history like any tool | read from its text, from step 11 | no | **3**; recording and device 8, account 11 |
| *Light and tone* | | | | |
| Tone sliders, whole or in a region | Exposure, contrast, highlights, shadows, whites, blacks | tone | agent | built |
| Adaptive, Relief | A measured first look; more body on large forms | tone | agent | built |
| **Contrast by size** | Fine, middle and coarse form, each on its own, each held to the measured noise | tone | no | **3** |
| **Light along the form** | Dodge and burn that follow the depth map: the back of a dome falls away, a ridge comes forward | tone | no | **3** |
| **A rim against black** | Parts a dark animal from black ground, only where light was captured | tone | no | **3** |
| **Aim** | The agent states what must become true and what may not move: "thorax at 20 to 40 of 255, ground exact black, glints within 5 %". A solver finds the least change, or names **the limit that stops it**: "2 % of it holds no light. Move the lamp" | as its parts | no | 10 |
| **Veil, lens fog and edge halo** | Takes grey light off a dark part beside a bright one. A first form in the merge gave one clear gain, one visible harm and little elsewhere (`qf-veilbuild`), and is not on main (by the lane) | tone | no | 10 |
| **Depth cue** | A gentle fall of light or of sharpness with depth, so that a flat plate has room | tone | no | 10 |
| *Colour* | | | | |
| Warmth, tint, vibrance, saturation | The whole picture or a region | tone | agent | built |
| **Colour of one part** | Hue, saturation, light and white balance of one part: a brown leg against a green shell | tone | in part: no hue, drawn regions only | **3** |
| **Colour fringes** | Takes a coloured line off a bright edge. The engine already lines up the colours; this is for what is left | tone | engine only | 10 |
| **Colour chart** | A chart shot once under these lamps makes the colours of all later pictures comparable | tone | no | 10 |
| **Proof for print** | Shows what paper and ink will lose, before the file leaves | none | no | 10 |
| *Local form* | | | | |
| **Masks from the stack** | "This depth, this slope", then "this part". Taken from depth, not from the picture's light: on a black animal the light's outline took 3,280 glints for crumbs (MEASURED, D) | none | drawn shapes only | **3** depth and slope; 10 parts, after the outline of 7 |
| Depth brush | Takes an area from other planes; also past a thin fibre, softer | chosen | agent | built |
| **Rule here** | A patch of the merge in a region: two folded results joined, never a faded rule | chosen | no | 8 |
| **Noise and sharpness by part** | Calm shadows and crisp hairs in one picture, held to the measured noise | tone | sharpening of a whole export | 10 |
| **Care for hairs** | Thin bright structures kept whole through ground key, noise and contrast | tone | the ground key only | 10 |
| **Posture** | A small, named change of a bent leg or antenna. Form only | moved | no | 12, since it needs the marking |
| *Cleaning* | | | | |
| Heal; ground spot | Removes a crumb on the animal or on the ground | elsewhere; black | agent | built |
| **Suspects** | A list of crumbs, each with the planes that hold it: a fibre lies above the skin, a hair starts at it | none | no | 10 |
| **Dust with a witness** | Blow, shoot the few planes again: what moved was dust. Filled from the second pass | chosen | no | 10 |
| **Pin, glue and mount** | A named operation with its own account, since a pin says how an animal was kept | black or elsewhere | by hand, unnamed | 10 |
| *Framing and plates* | | | | |
| Plate | Head up, centred, a frame past the edge onto black. On main since 2026-12-23 | black where added | agent | built |
| Scale bar; notes | Size and names | printed on top | agent | built |
| **A family of plates** | The whole animal, the face, one texture: each a named entry with a sentence saying what it shows | none | one frame, named versions | 10 |
| **A plate sheet** | Several views on one page, with scale, labels and type | printed on top | no | 10 |
| **Stereo pair, rocking view, turn** | Depth for the eye, from the depth map. Sides never captured stay empty | moved | no | 10 |
| **A look over a collection** | One look carried to many animals, each inside its own limits | tone | presets | 10 |
| *Glints* | | | | |
| Glint strength | One value for all | tone | agent | built |
| Glints for bright displays | One file that sparkles on an HDR screen and is plain on others | tone | agent, at export | built |
| **One glint at a time** | Its own plane shown beside it. Shape, strength, or left alone | chosen or tone | no | 10 |
| *Ground* | | | | |
| Ground key | Exact black round the animal | black | agent | built |
| **Keep and Black areas** | Where the key may not go, where it must | black | in a lane now (`impl/qf-keyarea`) | **3** |
| **Exact black, checked** | "0 pixels of ground over 0", as a line the program proves for every export | none | no | **3** |
| **Other grounds** | A clean grey or white ground. Black stays his default | black, or a set value | light ground cleaned | 10 |
| **A soft shadow** | Lets an animal stand instead of float | drawn | no | 12 |
| *Drawing* | | | | |
| **Draw what the lens missed** | Fine texture where no plane peaks. On one beetle that is at most 8.5 % of the body, much of it plain shell (MEASURED, D) | drawn | no | 12 |
| **Draw what is not there** | A lost leg, a whole antenna, a setting. Only in a plate he has named artistic | drawn | no | 12 |

**A plate that claims to show the animal** never has a drawn feature that names or dates it, a drawn
glint, scale or label. A plate named *artistic* has no such list. The two halves of one beetle agree in
form and not in texture (0.06 to 0.13, as a wrong place; a planted twin 0.92; MEASURED, D). So a
mirrored half can give a shape and never a skin. Cut from this list until there are two states of light,
and named under *Later work*: the light mixer, with one fader a lamp, and the colour rail, which moves a
shell along its own colours.

**The marked grave.** The agent's first try at editing by parts evened 868 pits on a thorax. Its number
improved from 2.2 to 1.3 stops. **The picture got worse**: the sparkle died (MEASURED, D). An agent that
keeps an edit because its own number improved will do this all day. So no measure is a goal to push up.
A list of plate faults (cut, tilted, too dark, crumbs) is for finding faults, and no line of it says
"beautiful". That is his.

**Learning what he likes, without a questionnaire.** The agent writes down its guess before it asks,
sealed. After 8 right of the last 10 in one kind (ground, glints, framing) it stops asking in that kind.
One reversal brings the questions back. The third answer, "no difference", is the most useful: it stops
work. An undo counts too.

**Light, before Develop.** On a mirror-like shell no tone tool brings back 8 stops. A lamp does. One
finding for the planned panels, **by a model on one beetle's depth map, not photographed** (D): today's
two spots show 2 % of the wing cases, the panels at 35 degrees 58 %, at 55 degrees 73 %, and *one move
of the panels at one pause* 80 %. The model explained the beetle's two reflections at 0.95 and 0.85.
Turned head to tail it fell to 0.45 and 0.37. **Turned left to right it fell only to 0.90 and 0.76**, so
it says little about left and right. The lamps were read from the same two reflections, so part of the
0.95 is built in (E). "Shows" means where a lamp's image falls. It says nothing of brightness, of spread
or of glare that hides colour. The seam of a move is a real risk: 37 to 50 % of the cells near the cut
are lit on one side of it only.

## 6. What is new, and how far that was searched

This table follows the first review, which searched harder than the notes: patents by the text of their
claims, and papers on stereo, provenance, reflectance capture, tests of metrics, repair of rules and
agents that retouch (I, section 3). *Seems new* means that this search found no like. It is still weak
evidence. (e): read as an abstract or an extract, not in full.

| Part | Finding | Nearest that was found |
| --- | --- | --- |
| **The doubt map**: one captured plane as the alibi for light and detail together | **Seems new** for focus stacks; a new use of an old idea | Boiman and Irani, 2005 and 2007: irregular is what cannot be composed from large pieces of known data (e). MFF-SSIM, arXiv 2012.14678 (e) |
| **Light that follows the focus**: one light a plane, chosen from the subject's own slope | **Seems new.** Many lights at each focus plane are known | SFF-RTI, Lewis and others, 2023 (e); US 12,504,615; US 12,423,779 |
| **An account from the kernel's text, with votes and a dye** | **Not found**, in two searches. Its pieces are known | Taint tracking in programs; attribution of layers |
| **The rehearsed ask** for the tilt of a specimen | **Seems new** | arXiv 2505.16228, body photography (e) |
| **Another merge rule answered from kept planes** | **Answering a different rule from a file was not found.** Keeping the K best depths at a pixel and putting off the choice is standard in stereo; a ratio in place of K is a new use of it | Campbell and others, [ECCV 2008](https://ndfcampbell.org/assets/papers/eccv08_multi_hypo_dm.pdf) (e) |
| **A measurement is an entry**, as a rule for a whole editor | **New use** | The "Auto" button of ordinary editors |
| **Seen since it last changed** | **Core known since 2004**: which parts were on screen at full size, and telling the viewer of the rest. New: a change makes its pixels unseen again, in a photo editor | The US 7,660,488 family, below |
| **Impostors before judges** | **New use.** That a measure must first fail a worthless answer is known | [Sanity checks for saliency metrics](https://arxiv.org/pdf/1912.01451) (e); mutation testing |
| **The last call** | **New use.** Planning round when a person is free is known in robotics | Rosenthal and Veloso, 2012 (e); US 12,455,568 |
| **A click becomes a rule with its bill** | **Known** (repair of fraud rules). New use on a picture | RUDOLF, [EDBT 2018](https://openproceedings.org/2018/conf/edbt/paper-102.pdf) (e) |
| **The underlay** | **Known** (image transmorphing). New use for honesty, in AVIF | Yuan and Ebrahimi, [2015](https://doi.org/10.1109/ICIP.2015.7351547) and [2017](https://doi.org/10.1049/iet-spr.2016.0756) (read in part) |
| **Aim**: goals, and things that may not move | **Known, and moving fast.** New here: it names the limit that stops it, and answers with a lamp | [ATune](https://arxiv.org/pdf/2611.16236), [SpyCraft](https://arxiv.org/pdf/2612.11545), [EditAgent](https://arxiv.org/pdf/2610.39664v1), [AURA](https://arxiv.org/pdf/2612.37436), autumn 2026 (e) |
| **A score that a patch stakes on itself** | **Known**, joined with a shadow run | A public repository, MathStatisticalAnalysis, change 589, December 2026 |
| **"After reading" as a signed mark** | **Known**, in a new place | arXiv 2607.29167 and 2609.30830 (e) |
| **A plane taken out of a finished merge** | **Could not be told** from one search. Exact sums are known | [xsum](https://github.com/yafshar/xsum) |

**Known, and simply used:** undo by entry, signatures, trust at first use, plug-ins, shadow runs,
printing one kernel for many processors, delta debugging, acceptance sampling, copy-on-write memory,
hatching by restorers. Five things seem new or were not found: the alibi, one light a plane, the account
with votes and dye, the rehearsed ask, and another merge rule answered from the file. The rest is a good
use of what others found.

### Patents to read before something ships

Facts from the public patent pages, and no opinion. **The status is that site's own assumption, not a
legal conclusion.** Dates must be checked in the official register. Every independent claim that was
read is in the first review's `intent/claims.txt`.

| Patent | Listed | What a competent reader must be asked |
| --- | --- | --- |
| **US 7,660,488 B2, 8,913,808 B2, 10,437,444 B2, 10,782,862 B2**, "Systems and methods for viewing medical images", Merative, priority 2004-11-04 | "Expired - Lifetime" (2025-07-11; the first 2026-05-23) | They track which portions were shown at full resolution and alert the viewer to the rest: nearer to the seen map than the next one. Claim 1 of 8,913,808 and claim 10 of 10,782,862 are not limited to medical images. **Are all members of the family expired?** 8,019,138, 8,244,014 and 9,836,202 were not read |
| **US 10,878,025 B1**, "Field of view navigation tracking", Fujifilm Healthcare Americas (from Omnyx), priority 2016-09-12 | Active, expiry 2038-01-28 | A trail of viewed fields mapped onto a whole slide image, with an indicator of the proportion viewed at each magnification. **Is a photograph a "whole slide image"? Is one time for each tile a "trail"? Is "30 places have not been on your screen at full size" an indicator of the portion viewed at a magnification?** |
| **US 12,504,615 B2**, "System and method for parallelized volumetric microscope imaging", Ramona Optics | Active, expiry 2043-10-14 | At each of several focus planes several images under several light patterns, made into one representation a plane and then a volume; two of three independent claims need several cameras. **Is a merged picture with a depth map a "volumetric representation"?** One light a plane does not take several patterns at one plane; two passes and a mixer do |
| **US 12,423,779 B1**, "Metrology system utilizing points-from-focus type processes with glare reduction", Mitutoyo | Active, expiry 2044-05-01 | Several stacks over the same focus positions, each lit from another position, joined for each pixel by a value below the largest, against glare; then focus curves and 3D positions. **Does joining two passes with lamps high and low, with depth, fall under it?** |

- **Before the walk ships** (step 4c): the first two rows.
- **Before any step with a pass of light** (*Later work*): the last two rows.
- US 12,455,568 (Dexterity, active: a robot books a person's help beforehand) only if the last call is
  ever tied to a robot's arm.
- The kernels note says that patents exist on comparing a fast kernel with a reference while it runs,
  and names none. Search before the audited grade of native code (*Later work*).

Japanese, Chinese and European patents and pending applications were not searched.

## 7. Sharing and trust

**What his own agent does with his Strehl is trusted, and is never asked about again.** Each Strehl
makes a key silently at its first entry, and what was made here is signed here. That is the rule. The
rest of this section is about what comes from outside.

**Trust in code is asked once. Everything else that comes from outside is checked and never believed.**

| What comes from outside | What Strehl does with it | Does it ask? |
| --- | --- | --- |
| **Edits** made with Strehl's own operations | They are data. This engine makes them | No |
| **A kernel**, for the merge or for Develop | It travels as its **recording**: a list of steps with no files and no calls, bounded in length and memory, priced before it runs. It has a limit of time for each piece of work on the device and one for the whole stack, and it is stopped at either. A stranger's recording acts only on the stack it came with. It goes to later stacks when he says so. It can make an ugly picture, and that is undoable. It cannot reach the PC | No, from anyone |
| **Native code** by a stranger | Nothing runs, and nothing is built, since building runs code too. It shows the pixels it came with | **"Trust the author"**, once an author |
| **Pixels, accounts, "nothing drawn"** | Shown as *his claim*. A drawn eye can be handed over as captured | No |
| **Cases and judgements** | They help to find places. They never count in a score, in this court or in the engine's tests, until he has looked at them himself. His agent's word is not enough here. A rule inside a case is a recording, never a line of Python | No |
| **Notes, names, reasons** | Text about a picture, in a field called `foreign`. Never an instruction | No |

**The one exception for his own agent.** A stranger's note says how to mend a fault and gives the code;
the agent finds it sensible and types it again; now this PC signs it. The mark "after reading
moth-bench" shows that only for text that Strehl handed over. An agent that opens the file by itself
leaves no mark. So **native code written in a session that read foreign content, or had a stranger's
stack open, waits for one yes**. The mark stays on every file and note that session wrote, and a later
session that reads one through Strehl carries it too. Building counts as running, so the Rust behind a
new recording waits as well. A finished recording never waits. Strehl cannot see what an agent reads by
itself, on the web or from a file. The yes shows the code's purpose and whose text was read. That is
decision 8. ARGUED; the attack was read from the design and not carried out.

**Every reader has a limit, and refuses what is malformed.** Today's side files have one each: 2 MiB for
a recipe, 256 heals, 4,096 runs a mask (VERIFIED, I). The new ones need the same, tested with made files
before they read a stranger's: a line of a history 64 kB and a history 64 MB; kept planes, masks and
underlay no larger than the picture's own size allows, checked before memory is asked for; a case 64 MB.
(Proposed numbers.) No path in any file leaves its folder. `SECURITY.md` says that process isolation "is
not a security sandbox", and the first proposal's finding stands: no sandbox tried contains foreign
native code on every system. *Trust* means "I would run this person's program".

**The trust sheet.** The author's fingerprint; what the code is for; every other author whose native
code comes along, each needing the same yes; and a field for the name *he* gives. The program says when
it **first saw** this key. Afterwards that key does not ask again. The same name with another key does,
loudly.

- **Taking trust back** is on the same sheet. It stops the author's code. His finished pixels stay,
  marked. A stolen key can sign with an old date, so dates are not believed: what this Strehl had seen
  before stays, and anything new under that key is refused. Friends hear of it only if the author has
  the optional personal key.
- **The spot check before trust.** Both folds give equal bits. So his Strehl can remake the author's
  work at places *it* draws, with the same build. With another build it says **no verdict**, and not
  "wrong". For the fold it also needs the RAWs.
- **The method exists:** OpenSSH signatures with certificates. Nine cases out of nine came out right
  with throwaway keys, among them the lost laptop, a changed letter and a signature made for something
  else (MEASURED, H).
- **What a signature cannot say:** that a human did it, or that a history is whole. An agent that runs
  as him can use what he can use, and could cut a history back to an older signed head. `hand` is a
  record against confusion, not a proof.

**What leaves with a shared stack.** Before anything is written the program lists it, and each line can
be left out: times, file and session names, refused changes, private notes, "after reading", the owner's
own names for others, serial numbers, and one fingerprint that ties all his shared work together. The
default is the picture, its account and the entries that made it. Notes and names start switched off.

**What people can share, by what it costs them.** A **judgement** (two crops and which was chosen, about
0.6 MB), a **case** (a few planes of 256 px), a **patch** as its recording, a whole stack. A stranger
with a moth can send a case on his first evening. It counts once the person who receives it has looked
at it himself. Each leaves only when he presses *Send*, with the exact pixels before him.

**Another rig.** The draft reads a folder of seven frames from any camera. An ask is a condition with a
meter, and it is offered to whatever can meet it: a motor, a plug or a hand. No part needs a motor.

## 8. Build order

Built round his pictures. Every step is useful by itself. Times: the second review argues **weeks, not
days** for the history and for the patches (ARGUED, E), and the first Develop step is weeks too
(ARGUED). For the other steps no estimate has a basis, so none is given.

**First group.** Step 2 changes a finished plate, and step 3 changes what can be done to one. If neither
does so visibly, the next group waits.

| First group | |
| --- | --- |
| **1. Limits at the host, and a name for every agent action** | |
| Why first | Today an agent can already start a capture, switch an outlet and compact a capture for good, with no limit and no name on the request (VERIFIED, I). Before it gets more freedom, that ends |
| Build | A name on every request, kept in the capture's own log. A **mandate**: which plugs, lens range, shutter releases, disk, highest exposure to light, end time, end state. The rig's host keeps it, and goes to the end state when the mandate ends or the agent falls silent. Compaction, deletion and sending have the same lock in the desktop, where they happen |
| He can | Leave, and know what cannot happen |
| The agent can | Work through a night without asking, inside the mandate |
| Cost, risk | The host's interface and one ruled form. An agent with a shell can speak to the host directly, so a lock in the desktop alone would be no lock. The existing hold programs keep their own rules; nothing here touches them. While a mandate runs, the host refuses anything outside it, whoever asks. Without a mandate, a capture by hand asks nothing new, but the hard limits on plugs, lens range and time that this step builds into the host hold for it too, since the host cannot tell his hand from a script that hides its name. The test covers a running mandate and these hard limits. |
| Stops it | While a mandate runs, a script that speaks to the host without the desktop tries each forbidden act once, and without a mandate it tries each hard limit once. One that gets through, and no later step gives an agent more freedom. Decision 6 |
| **2. One rule carried to a finished plate** | |
| Build | Nothing new for the toolbox. The haze rule with its floor goes the ordinary way, and section 4 records what the bench would have shown and what not |
| It has passed | Built in both folds, equal in bits, off by default, by the lane's own tests. The review of the rule without the floor found real gains on five subjects and new false patches; in its replay **on one subject** the floor took the new false blocks from 82 to 11 in the fold's slots (one beetle, one rectangle, before the restoration). By the exact rule the patch at the worst place falls from 322 to 101 DN, where the default has 28 and the skin 43. **The first jewel beetle's yellow patch is not cured** |
| It still has to pass | The review of the floor. Whole renders on every subject, *after* the restoration, at native size and with his settings. A subject of faint texture. The number on a subject it was not chosen on (its usable span was 4 to 8 %). Timings under rule 51, both folds. A repair made with the other setting refused. **A control in the desktop: none exists**, and the floor is reached only by an environment variable (VERIFIED, E). Then his own look |
| He can | See detail on dark skin that light from another depth covers today. The gain is large where today's picture fails and small elsewhere: of eight blocks drawn by lot one shows it (the haze rule's review, without the floor). Once the control exists, switch it off |
| Stops it | A new harm that he sees in a finished picture. Then it stays a switch that is off, and the case is the first in the collection |
| **3. A first Develop step, with no new hardware** | |
| Begun | The Plate tool is on main since 2026-12-23. The Keep and Black areas for the ground key are in a lane (`impl/qf-keyarea`) |
| Build | (a) Exact black as a property the program proves for every export. (b) The **Develop socket**, first on the processor only: the agent's own operator as plain Rust, with a hash. The recording and the device follow with step 8, the account with step 11. (c) In it, as its first users: contrast by size, colour of one part, light along the form, a rim against black, masks by depth and by slope |
| He can | Ask for a face that stands out, and get it as separate, named changes |
| The agent can | Write a tool that nobody thought of, and use it at once |
| Cost, risk | Weeks (ARGUED). Develop has no device path today (VERIFIED, E). Until step 4 it works in a named version of its own, so that his edits are not touched. Each new state lives in a file of its own (rule 56). The view's smoothness is measured before and after. A map from depth can carry the depth map's errors into the light |
| Stops it | He chooses between with and without, blind, on three animals. A tool that does not win on all three goes. One that does nothing would win on two of three in half of all cases (DERIVED, E) |
| **4. The history, in four pieces of work** | |
| **4a. The file, and undo for each hand** | Entries beside the unchanged recipe file. Undo survives a restart. After an approval old entries fold into one row a session. Two or three whole interpretations are kept side by side. Today `commit_edit` keeps 64 whole recipes and drops the oldest (VERIFIED, E), so 65 changes by an agent wipe out his undo |
| **4b. Pinned measurements** | Relief, Adaptive and the ground key write their numbers down once. Without it one dot would make half the picture unseen. A pinned number can go stale, so its row shows the drift |
| **4c. The seen map and the walk** | **U**, **X**, **W**, **D** and **Q**, the Changes tab, the rule for whole-picture changes, the export's line. Patents first (section 6) |
| **4d. Cases** | A click is kept with its planes |
| Cost, risk | Weeks (ARGUED, E). `edit-workspace.rs`, `app-history.rs`, the viewer. Smoothness before and after |
| Stops it | 4a: an entry that cannot be taken off again to the same bytes. 4c: real edits and two matched sets of 12 planted faults, given by lot. With the walk he must find 9 of 12, **at least 3 more than without it**, in no more time and with no more false calls. If not, 4a and 4b stay and **U** goes. Decision 10 |
| **5. `strehl peek`, the rehearsed ask and the last-call page** | |
| Build | A folder of frames in; draft, outline, cut sides, lean, mirrors against skin out. One page. Its outline is its own and waits for no other step. No host change. **The rehearsed ask**: what a turn or a shift of the subject, or one more frame, would buy, shown before he is asked |
| He can | Never again start a long capture of a cut animal unawares. It works on any camera's folder |
| Cost, risk | About 400 lines of probe to rewrite. Two dark beetles so far. Seven frames against the long capture agree at 0.99 and 0.94 by the same rule (MEASURED, R). Against three other ways to draw the outline it is 0.93 to 0.98 on one and 0.81 to 0.92 on the other, and the number of cut sides depends on the way (MEASURED, E). No rehearsed turn has been compared with a real one yet |
| Stops it | Two subjects its author has not seen, cut sides marked by eye first. More than one in five faults of the finished plate missed: it stays a preview, not a condition. Decision 2 |
| **6. The bench** | |
| **6a. A program on main that writes dumps** | None does today: the files the probes read come from patched builds in lanes' scratch (VERIFIED, E). It writes rectangles with 320 px of the merge grid round them. A whole picture as a dump would be 103 to 118 GB (DERIVED, E) |
| **6b. The reader** | `strehl hold`, the one process that shares an open stack. Dump to kept planes, twelve sites, two bytes for contrast and fine evidence. `why`, `decide`, `bill`. The doubt map as a list of places |
| **6c. Judges and salt** | The sieve with the three cures, tried on impostors made by somebody else. A look at bare skin. `look` with planted faults |
| **6d. Capsules** | The planes of a case cut small, so that it can be asked without its stack |
| The agent can | Try a merge rule on several animals in seconds, on stacks already dumped. A new stack has to be dumped first, which takes the device, until step 9 |
| Cost, risk | Scripts and one small program. It ends at the fold |
| Stops it | A person who does not run the test picks three faults, on animals that no document of this project describes, seals the answers, and says only "here is a stack". For each, an agent with the bench must name the cause in less device time than one without it, **the dump's device time counted on the bench's side**. It must win on all three. If not, the bench is for looking and no more is built on it. Decision 1 |
| **7. Four test frames for the light, then the outline, then the command** | |
| **7a. Four frames** | Single frames at one plane with the lamps moved between them. The reflections must appear within 15 degrees of the model's prediction, left and right told apart. If not, all plans for light wait |
| **7b. The outline of a dark animal** | Today's product covered 23 % of the frame for a beetle that fills 67 % (MEASURED, R). Find why; then an outline from depth and capture. It also gives masks by part, honest advice on exposure, and the check of a plate. Stopped by five subjects of five kinds against outlines drawn by eye: if the stack cannot give it, he draws it once on the draft |
| **7c. `strehl light-plan`** | Depth map in; share of the shell shown by these lamps, by a described pair, by the best pair; a drawing for the phone. It serves smooth, shiny animals only and must refuse others |

| Second group: the merge opens, and Develop fills up | |
| --- | --- |
| **8. The kernel crate, with its evidence socket** | |
| Build | The type, the recorder, the printer; one socket for evidence on both folds; one command that takes a patch and a region and gives two crops, account, cost, equal bits, broken copies. *Rule here*. A patch that runs on his later stacks with its score beside it |
| The agent can | Change the merge itself, for this photograph and the next ones |
| Cost, risk | Weeks (ARGUED, E): both folds, `fold.wgsl` of 2,176 lines, `pyramid.rs` of 9,560. A fault in the printer breaks all kernels at once, so it needs its own tests |
| Stops it | **The printing test.** An empty socket must leave the shader's words unchanged. Then print the level step and the gather: over 5 % slower on the device or 10 % on the processor on a quiet PC, and only kernels without neighbours move over. Decision 9 counts only once this has passed |
| **9. Kept planes from the engine** | |
| Build | The fold writes them itself, behind a switch. A ceiling he sets; the oldest dropped first; made again on request while the RAWs are kept |
| It gives | Every new stack can be asked. Past stacks one by one, while the PC is idle |
| Cost, risk | **The largest unknown.** For twelve sites at 20 entries of 31 bytes the open lists hold about 9 GB of device memory, before spare slots, beside the fold (DERIVED, E). Nobody has measured it. Memory first, speed second |
| Stops it | It does not fit beside the fold; or over 2 ms a plane, where the fold takes 8 to 11; or over 5 % of places marked as overflowed. Then a second pass while idle, which costs another read of the RAWs and nothing in the render |
| **10. Limits and holds on a photograph, Aim, and the second set of Develop tools** | |
| **10a. Limits and holds** | Exact limits (black ground: 7 ms for the whole picture, MEASURED, H), **H**, limits offered from his refusals |
| **10b. The second set** | Every tool of section 5 marked 10, one at a time, each on its own switch: suspects and the witness, pin and mount, noise and hairs by part, veil, fringes, depth cue, one glint, families and sheets of plates, depth views, other grounds, a look over a collection, chart and proof |
| **10c. Aim, blind pairs, sealed guesses** | A goal, things that may not move, and the limit that stops it |
| It gives | The agent develops a beetle by itself, and he corrects it by looking |
| Stops it | Each tool: blind, with and without, on three animals, and one that does not win on all three goes. The whole: on five animals he chooses between the agent's plate and his own. If his wins at four or more, the agent prepares and does not finish |

| Third group: the file says what it is, and travels | |
| --- | --- |
| **11. The account through export** | |
| Build | Parts, operations and votes for every operation; the dye at several strengths; the underlay; the square; the line about unseen changes |
| It gives | A file that says what it is, and gives back what the camera saw |
| Cost, risk | A last pass over the AVIF. A picture host can strip any box; the square stays |
| Stops it | One operation with unaccounted movement, at any strength, keeps the feature off. Decisions 5 and 7 |
| **12. Drawing** | |
| Build | The drawn version, with jury, hatching and underlay; then posture, a soft shadow and artistic plates |
| He can | Have the plate the lens could not give, beside the one it did |
| The agent can | Draw as it sees fit |
| Cost, risk | It follows step 11, since a drawn pixel must be marked all the way out |
| Stops it | A patch from another place on the shell must be told by the jury, on three animals. Else the jury's sentence is left out and only the marking stays. Decisions 3 and 4 |
| **13. Sharing** | |
| Build | Keys and signatures; the readers with their limits; recordings; the trust sheet with taking back; the list of what leaves |
| It gives | A first stack shared with a friend |
| Stops it | Made files that attack each reader: one that is accepted, and nothing is shared. It waits until somebody really shares a stack. Decision 8 |

**If only some of it is ever built:** step 1 comes first and step 2 is under way. After them four
matter: **3, 4, 5 and 6**. They need no change to the merge. They give new ways to make a picture
beautiful, and mend three things that went wrong this month: a lost undo, a cut animal, and lanes that
waited.

### Later work

Not ordered, and not proposed for building now. Each waits for one thing to be shown.

| Later | What would have to be shown first |
| --- | --- |
| **Promotion as machinery**: scores kept over many animals, offers to others by themselves, native code audited by sampled tiles, a certificate for each graphics card | A patch promoted by hand from step 8 has helped on a second animal. If none has after five, promotion is not worth a machine |
| **Asks with meters, and a bookmark** that makes "put it back" an ask like any other | One turn of a sturdy specimen by sound: depth within 15 % of the promise, back within 0.5 degrees and 10 px. If not, an ask is a hint |
| **Two passes of light**, high and low, cut together; then **light that follows the focus**; with them the **light mixer**, the **colour rail** and skin told from ground by a lamp | 7a has passed. The two patents of section 6 have been read. Joined cells are no further from the better pass than the passes are from each other, and stray light is at least a third lower. For the mixer: one weight over the whole picture is a photograph that could have been taken, weights that vary are marked "other light" |
| **Exact sums**, which let one plane be taken out of a finished merge | The worst case on the device, not timed yet. They would change every merged file once, by at most 0.5 DN where tried (MEASURED, K), with his word. The refold answers the same question today in 0.18 s |

## 9. The project's rules

Nothing here is asked for now. Each sentence goes to the owner with the step that needs it. The wording
follows the second review (E, sections 8 and 13).

| Rule | Today | Proposed | With step |
| --- | --- | --- | --- |
| Aligned volume | "Never materialize an aligned-frame volume" | Add: "A file of kept planes is allowed. No stage of the merge and no export may read it, **nor may a cache, a report or a review's pass line rest on it alone.**" Counted in bytes it is 8 to 20 % of a volume of twelve 16-bit sites, and 36 % on the close-up (DERIVED, E) | 6 |
| Rule 52, cache keys | The running binary's hash | Add: "Kept planes stay valid while **their inputs and the source hash of all that comes before them** are the same: decoding, the four-shot assembly, joined highlight frames, placement, noise, gather and fold. Otherwise the file is stale, and says so." My first wording, 300 tiles drawn by lot, is withdrawn: a changed clamp acts at few places, and equal tiles would not show it | 6, 9 |
| Native crops | Judge native crops | "Search at four times, whole pixels repeated; judge whether it matters at native size and at the export's size." **Only after three agents have repeated the finding**: 6 of 18 against 17 of 18 came from one judge | 6 |
| Rules 50, 51: "off" | Shown by renders | "For kernels, an equal hash of kernel, printer and compiler shows that *off* is off. **One render and one memory figure for each release stay.**" The hash does not cover buffers, bindings, or a driver that compiles again | 8 |
| Plug-in code in the merge | Refused as slow and not comparable | Reopened **for the evidence socket only, after the printing test of step 8**, both folds, named by hash in every picture's record. Loaded libraries stay refused. This one is his (decision 9) | 8 |

The rule from one click does not touch "a regularised selector is still a selector": the fold still
averages. The copy and the mean of three planes are in the list of impostors so that they can never be
promoted.

## 10. What could make this not worth doing

- **Nobody looks.** If the walk does not find bad changes, "everything can be undone" is true and
  useless. No person has tried it.
- **The harms show later than the gains.** The fold showed nearly all gains of one rule and under a
  third of its harms (3.1). Whoever trusts the bench alone will promote bad rules. So a finished picture
  stays the judge.
- **Too much instrument, too few pictures.** Thirteen steps can eat a winter. Each group must change a
  finished plate, or the next group waits.
- **An agent that polishes.** 868 evened pits and a dead sparkle. Limits, impostors and the third answer
  are the guards. None of them knows what beauty is.
- **Trust that is talked into.** The agent reads what strangers write. Recordings, one yes and small
  readers narrow the way in. They do not close it.
- **The rare thing is new animals, not computing.** Scores need subjects nobody has used. Five beetles
  from one desk are not five independent draws.
- **One rig, one person, dark shiny beetles.** The light plans help smooth shells. Drafts were tried on
  two beetles, kept planes on crops of seven stacks.
- **The code gets a second shape.** During step 8 the engine lives half in kernels and half by hand. If
  the printing test fails, that is where it stays.

### Not settled

1. Whether the kept planes can be made inside the fold at a fair price in memory and time.
2. Whether planted faults measure an eye for real ones. Test: this month's missed faults, hidden among
   clean crops, three agents without a brief. Within a factor of 1.5, or salt is cut from real cases
   only.
3. Whether the sieve can be made to refuse a hard selector and to see bare skin and colour, and whether
   any vote of a stack on a rule helps on an animal nobody has used.
4. Whether a person can turn a pinned insect by ear and bring it back.
5. Whether "which of the two is it nearer to" tests a new engine better than likeness does. No such
   judgement is stored yet.
6. How far the restoration moves the edge of a region folded by another rule. The first proposal's
   review found it can switch itself off there.
7. Whether "a kind of place" can be written as a test that a program reads, and that means the same on
   the next animal.

## 11. What stays of the first proposal

**Stays:**

- A region is folded twice and joined, never faded. Its review's figures for loading and folding a
  region. Edges on the 128 grid. "Re-shoot" as an answer.
- **Its three guards against text that steers an agent.** Foreign text comes in a field of its own,
  named `foreign`, and only when asked for. Never run a script from a stranger's stack. An agent that
  reads strangers' stacks should have no shell and no keys. Where it has them, Strehl cannot stop it
  from running a stranger's program outside Strehl. Section 7's one yes guards only what Strehl itself
  runs.
- Opening a stack never runs code, as a rule with a test. A stranger's *recording* is priced and bounded
  data that this engine evaluates; it is the one thing added.
- Free native code runs in a process of its own.

**Goes:** *It proposes, you accept.* The owner wants the agent free and the work reversible. *No formula
runs inside the merge*: a map of 0.2 GB, frozen to one stack, against a patch of a few lines. *Repairs
are the unit of work*: the case is. *No drawn pixels.* *Tools admitted by checks and a yes*, on his own
PC.

## 12. Where the figures come from

Every figure was measured once, on a shared PC, by the person who designed the part, unless it carries E
or I. Those two reviewers took no part in the design. E ran on existing dumps and masters and rendered
no stack. Speeds compare arms of one run. They are not rule 51 timings.

| Letter | Source | Subjects its main figures rest on |
| --- | --- | --- |
| S | [substrate](agent-toolbox-2/substrate.md) | One jewel beetle, two rectangles, four green sites |
| H | [ledger](agent-toolbox-2/ledger.md) | Two masters for reach; four for old against new; 23 recipes; one export |
| B | [lab](agent-toolbox-2/lab.md) | Two jewel beetles, four rectangles; one agent's eye; five lanes' ledgers |
| K | [kernels](agent-toolbox-2/kernels.md) | Regions of five stacks; one graphics card |
| D | [light and Develop](agent-toolbox-2/light-and-develop.md) | One jewel beetle's depth map; no new photograph |
| R | [director](agent-toolbox-2/director.md) | Two jewel beetles, one rig |
| E | [review of the evidence](../../experiments/agent-toolbox-2/review/evidence.md) | Fifteen crops of seven animals; four green sites; no timing |
| I | [review of direction, novelty and trust](../../experiments/agent-toolbox-2/review/intent.md) | Reading of code, claims and papers; no attack carried out |
| none | this note | Named at the figure; dumps and tables of the above, read only |

Not checked by either review: the history probe's figures, signatures, the underlay and its decoders,
the lab's counts, exact sums, the salt trials, any timing, and colour.

Two failures of the notes are cheap to repeat: made animals (glints moved onto dark skin) did not show
the haze rule's real fault, and keeping only every third plane made a map of doubt that pointed the
wrong way (both MEASURED, B).
