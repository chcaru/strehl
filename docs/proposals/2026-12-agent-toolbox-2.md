# Agent toolbox 2: a stack that can be asked, changed and taken back

**Status:** Proposal. Nothing in it is built into Strehl. Not yet reviewed.
**Date:** 2026-12-23. **Ledger row:** `agent-toolbox-2-design-2026-12-23`.
**Made from:** six design notes in [`agent-toolbox-2/`](agent-toolbox-2/), with their probes in
`experiments/agent-toolbox-2/`, and five probes of its own (`experiments/agent-toolbox-2/synthesis/`).
**Follows:** [the first proposal](2026-12-agent-toolbox.md). Section 11 says what stays of it.

## 1. For the owner

**What a session would be.** You pin a beetle. The agent does the rest it can, and asks for your hands
while they are still there.

1. **Draft** (the desktop, or the phone at the stage). Seven single frames, then a small picture of the
   finished plate. The agent holds it against what you want of a plate: "The rear is cut, and six legs.
   A smaller magnification mends it. Nothing else needs you." You move, or tap *Leave it*.
2. **Last call.** One line stays on the screen: "After this I need nobody for 3 h 35 min." You go.
3. **Capture.** The agent works inside limits you agreed: which plugs, how long, which end state. It
   writes down beforehand what it expects, and stops if the world disagrees.
4. **The hunt.** It looks where no single photograph agrees with the picture. It asks each such place
   which planes made it. It writes a rule against the fault, in minutes, at the engine's speed, and
   tries it.
5. **Develop.** It lifts the thorax, clears dust, frames three plates. It changes what it likes, at
   once.
6. **You look.** Not at a list of 163 changes. You press **N** and the picture moves to the next place
   that changed and that has not been on your screen. Hold **\\** to see it as it was. **X** turns it
   down. "It got worse here" (**B**) brings back the one change that did it.
7. **Your answers stay.** Each place you judged is kept. The next engine is asked at all of them.
8. **The letter.** One picture, three lines, a few pins: "Here I would have asked. Changing it is free",
   or "needs one more frame while she still stands".

**What you can always do.** See who changed what, and why. Undo your own last act without touching the
agent's, and the reverse. Switch off one change, a kind, or a session. Hold a place, so that nothing
later moves it. Break any rule yourself: rules bind the agent, not you. Take every drawn pixel off
again, even from the exported file.

**What changes in the work.** Today an idea about the merge costs a build, a place in the queue and a
render. Here most ideas are answered from a file in seconds, and only the good ones reach the device.

**What is honest to say now.** The parts were tried alone, on one to six subjects, by the people who
designed them. No part has been joined to another. No person has used any of it.

### The decisions only you can make

| | Question | My answer |
| --- | --- | --- |
| 1 | May Strehl keep a second file beside a picture, 2 to 4 GB, so that other rules can be asked later? It is never used to make a picture. | **Yes** |
| 2 | Before every long capture, must a draft of the plate have been looked at, by you or by the agent? | **Yes** |
| 3 | May the agent draw fine texture where no plane is sharp, only when you ask for it, in a version of its own name, visibly hatched at full size? | **Yes** |
| 4 | Should an exported picture carry the captured pixels beneath: *Drawn* places only, *All* edits, or *None*? | **Drawn** |
| 5 | The planned light panels: a height that can be set from 20 to 60 degrees, and not fixed at 35? (That 60 clears lens and posts is not checked.) | **Yes** |
| 6 | Half an hour of your eyes, once, to test whether the walk with **N** finds bad changes better than a list? | **Yes** |
| 7 | This design needs new sentences in five of the project's rules (the table in section 9). All five? | **Yes** |
| 8 | Exact sums let one plane be taken out of a finished merge. They change every merged file once, by at most 0.5 DN where tried. Now? | **No** |

Not a decision, but a duty: a patent on showing where a viewer has looked must be read by someone
competent before the **N** key is released (section 6).

## 2. The design as one thing

### One principle

**What can be undone is never blocked. What cannot be undone is asked first.**

A pixel, a rule, a recipe, a kernel for this photograph: the agent just changes it. A brittle leg, a
lamp, a file that leaves the PC, a stranger's code, a deletion: these wait for a person, or for limits
that a person set before. Everything below follows from that line. Freedom is only as wide as undo is
good, so undo comes first in the build order.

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

Read it as a chain. Each part is there because the next one needs it.

1. **The history** makes every change separable. So the agent may act without asking.
2. Because it may act without asking, there will be hundreds of changes. So review is **looking at
   places**, and the program must know what has been seen.
3. A look ends in a click. The click is kept as a **case**: this place, these planes, this is right. It
   is the only thing in the system that no program could have made.
4. A case is only useful if it can be asked again cheaply. The **kept planes** answer it in
   milliseconds, for this stack and for every past one.
5. The kept planes also tell where to look before anyone has clicked: the **doubt map**.
6. A rule that answers the case becomes a **patch**: one text, run on both folds at full speed, off
   without a trace. Its text also says what it does to the honesty of a pixel.
7. A patch wants to be used wider. The next animals decide: it is **watched** there before it acts
   there.
8. Where the kept planes hold no answer, there was no such photograph. Then the loop leaves the computer
   and becomes an **ask** to the person at the stage, with a picture of what it buys.

### One word for each thing

The notes used different words for the same parts. This proposal uses these.

| Word here | What it is | In the notes |
| --- | --- | --- |
| **history**, **entry** | Every change of a photograph, with hand, reason, measure, way back | ledger |
| **kept planes** | At each place, every plane that some sensible rule could still elect | undecided master, front, digest |
| **the bench** | One process that owns an open stack. Desktop and agents are equal clients | `strehl hold`, workbench, `strehl-lab` |
| **case** | A place, the few planes that still show it, what is right, who said so | standing question, verdict, capsule, counterexample |
| **patch**, **socket** | A kernel in a named point of the engine | the same |
| **scope** | How far a patch or edit applies, from one place to everyone | the same |
| **watch** | A patch computed one scope wider than it acts, only to score it | shadow, standing prediction |
| **limit** | A checked statement that the agent's entries keep: "the ground is exact black" | contract, rule, hold |
| **hold** | The finished pixels of a place, kept against all later change | hold here |
| **account** | Who put the light into a pixel, and who had a vote | class, shares, dye |
| **ask** | A request to a person, with a picture of its result and a meter | the same |

### The parts

**History** (note: ledger). Every change is one line in `X.strehl-history.jsonl`: who, why, which
fields, which tiles, how much light moved, what would show it wrong. Fields keep the list of their
writes, so any entry can be switched off, always, without a merge. Today's recipe file is still written
unchanged, so an older Strehl keeps working. 10,000 entries are 5.8 MB and read in 20 ms (MEASURED, H).
Before an entry lands, the program takes it off again and compares: undo is rehearsed.

Two parts are not obvious. **The agent nudges, it does not set**, so two hands on one slider can be
taken apart. **A measurement is an entry.** Relief, Adaptive and the ground key read the whole picture
to find their numbers. One dust dot cleared on one beetle moved half of all pixels a little, since
Relief measured again (49.8 and 66.9 % on two masters; 0 with Relief off; MEASURED, H). So such numbers
are written down once and stay, until someone asks for a new measurement. That is one visible entry.
Without it nothing is separable, and nothing could be "seen".

**Seeing.** A tile counts as seen when it was on the screen at full size, settled, since its last
change. **N** walks the unseen ones. Changes come as kinds, and each kind shows the one that moved most,
a typical one and **the oddest**, which is where one bad change hides among 163 good ones. A blind mode
mixes in equal pairs and planted faults, and tells you your own score.

**Kept planes** (note: substrate). A render reads every plane, decides, and forgets. Here it leaves
behind what it decided from: at each place and level the planes that no other plane beats by three times
the evidence at no less contrast. Other rules are then answered from the file, for the whole picture,
without raws or engine. Section 3.1 gives the figures and the limits. From the same file come:

- **the receipt**: how many DN each plane and level put into a place, adding up to the pixel (to 0.001
  DN at nine places; MEASURED, S). It found that four of seven known places look right today only since
  a clamp catches a sum below zero;
- **the rule from one click, with its bill**: "a floor of 1.5 % gives this place to plane 99, and would
  move 22 % of the picture. Here are ten places it helps and ten it might harm";
- **every past stack as a witness**: 50 stacks are 100 to 200 GB (DERIVED), asked in about a minute of
  computing, with the raws on a cold disk.

**The doubt map** (note: lab). A true place has an alibi: one captured plane shows both its light and
its detail. Haze has none: its detail is from plane 76 and its light from plane 2. White on the map
means that no single photograph explains the place. It was told nothing about haze and still ranked
wrong blocks above right ones with a score of 0.98 and 0.97 of 1 on one beetle and 0.99 and 0.96 on
another (MEASURED, B; part of that is built in, 0.88 and 0.78 without). It is a map of doubt, not of
faults: two depths in one block are white too.

**The bench for experiments** (note: lab). An experiment is one file: question, arms, subjects, judges,
pass lines. The bench tries the judges on wrong pictures first, adds the placebo, pins what the arms
must have in common, freezes the lines, shares equal runs between lanes, and writes the record.
**Salt**: it hides faults of known size in what an agent looks at, so that "nothing seen" comes with a
number.

**Patches** (note: kernels). A kernel is a plain Rust function over a type it knows nothing about. Run
with numbers it is the processor's fold. Run with a recorder it prints the shader. Run with other types
it says what it reads, what it costs, which tests it lacks, and whose light it passes on. 0 of
361,304,064 values differed from the engine, and on the device it ran at the engine's speed, 1.051
against 1.044 ms (MEASURED on a busy PC, K; pieces of the fold, not the whole). The empty socket has the
same hash as no socket, so "off" is a fact and not a campaign. A first try needs no compiler and costs
1.0 to 1.5 times the engine's time at 16 threads.

**The stage** (note: director). A draft from seven frames, a rehearsed ask, a last call, a bookmark that
makes "put it back" an ask like any other. **The light** (note: light and Develop). The depth map of a
smooth shell says which lamp position lights which part. **Develop** is section 5.

### The bench, and why nothing gets slower

`strehl hold <stack>` owns the open files and shares them as named, read-only memory. Commands go by
messages, data by memory. Any language can map it. An agent may also take a private copy and write into
it with its own code. The difference is then the edit (0.1 ms to open, an edit of 512 x 512 values 2.6
ms; MEASURED, S). Each answer states how far down it came from:

| Level | Question | Read from | Time |
| --- | --- | --- | --- |
| 0 | What is here, who made it, was it clamped | kept planes | milliseconds (DERIVED, S) |
| 1 | Another rule, on screen | kept planes | about 40 ms a view (DERIVED, S) |
| 2 | Another rule, whole picture; all stacks | kept planes | about 1 s; about a minute and the reading (DERIVED, S) |
| 3 | The exact answer for a region | a region's planes on the device | 0.18 s at 512 places a side once loaded, 5 to 6 s to load (first proposal) |
| 4 | Another placement, gather or noise model; anything that ships | a render | 57 to 91 s (first proposal) |
| 5 | Light that was never captured | a person or the rig | minutes |

With no agent at work there is no bench, no kept file and no history beyond your own edits. Rule 51
holds for each part: off costs nothing, shown by the kernel's hash where there is one and by a render
elsewhere. The bench uses the processor and stops while a render runs.

## 3. The conflicts, settled

The notes disagree in six places. For each: what decides, and whether that was a **probe** or an
**argument**. Tables are in `experiments/agent-toolbox-2/synthesis/tables/`.

### 3.1 Can another rule be answered after the fold? (probe)

Substrate kept planes by a ratio and measured it on one beetle. Kernels kept the strongest 8 or 16,
found that wrong on the dragonfly, and concluded that nothing kept from a fold can answer. Both were
right about what they tried. This probe ran both ways of keeping in one fold, on crops of five other
stacks (`front-probe`; MEASURED). *Off*: over 1 DN and over 1 % from the same rule decided with every
plane.

| Animal, planes | The contrast floor moves | Off, 16 strongest | **Off, ratio 3** | The haze rule moves | Off, 16 strongest | **Off, ratio 3** | Entries a merge px: 16 strongest, ratio 3 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Dragonfly, 151 | 40 % | 12.0 % | **0.071 %** | 50 % | 15.3 % | **0.124 %** | 19.3, 19.6 |
| Beetle, 107 | 19 % | 4.9 % | **0.003 %** | 14 % | 4.2 % | **0.002 %** | 12.2, 6.6 |
| Weevil, 199 | 16 % | 4.3 % | **0.001 %** | 17 % | 3.5 % | **0.001 %** | 21.5, 18.7 |
| Scarab, 135 | 45 % | 15.6 % | **0.001 %** | 50 % | 17.7 % | **0.007 %** | 21.3, 20.6 |
| Close-up, 64 | 16 % | 3.8 % | **0.000 %** | 39 % | 2.9 % | **0.000 %** | 21.0, 17.9 |

The line written before the run was 0.5 % on every animal for today's rule, the floor and the haze rule.
The ratio passes. The strongest 16 fail everywhere, in about the same room or more. By a stricter count,
over 1 DN alone, the ratio is off at up to 1.1 % for these three rules. **It matters which planes are
kept, not how many.** A strong plane's near twin adds little. A weak plane that wins on contrast may be
the next rule's choice.

Its limits are as clear:

- A gentler exponent (halved) is off at 0.2 to 1.5 % (by the stricter count far more), and a rule that
  prefers *dark* planes at 0.4 to 2.3 %. The second breaks the promise that more evidence is never
  worse. The bench must know a rule's family and say when a rule is outside it.
- Single places stay far off: 502 DN at the worst place of the dragonfly.
- **The file is larger than the first note thought.** Its beetle needed 10 entries. Four of these five
  need 18 to 21, so a whole picture is 2 to 4 GB and not 2 (DERIVED).
- It speaks of the merge only, before restoration.
- In the first run today's rule disagreed with the device's own planes on three crops: small crops lose
  a level that the whole picture has. The control found it. The table is from the repaired run. The
  close-up keeps 0.37 %, at most 7 DN, unexplained.

So each has one job:

| | For | Never for |
| --- | --- | --- |
| **Kept planes** | Finding a rule: over a whole picture, over all past stacks, with no device and no raws | Making a pixel that ships |
| **Refold of a region** | The exact answer; the slider in your hand, about five pictures a second (DERIVED, K) | Searching a picture or a library |
| **The strongest few** | Explaining one place in words | Deciding anything |
| **A render** | The picture | Asking questions |

### 3.2 What is the truth? (probe)

The round began by calling a single sharp plane the truth of its place. It is the best witness and not
the truth. On a third and a quarter of the textured blocks of two passes it does not agree with itself
(MEASURED, B). Worse, any judge built on closeness to it crowns the **copy**: each block cut from its
sharpest plane, an arg-max that this project refuses as a merge. Two ideas lean on that plane: the rule
from one click with its bill, and kernels' "election", where a stack's own firm places vote on whether a
rule applies.

The probe let 14 false pictures and two honest rules stand for election, on two beetles and four
rectangles (`ballot.py`; MEASURED):

- **The copy wins.** Voters who like closeness to the sharp plane elect it at 100 % of blocks on all
  four.
- **A second witness does not stop it.** With the doubt map as the judge (sharp plane removed) the copy
  is elected at 94 to 100 %, and *a wrong plane taken whole* at 100 %. That witness likes any single
  photograph.
- **Admission before election works.** Two lines, both read where today's picture is already right: the
  detail error there may not rise by a tenth, and the picture may not lie nearer to one noisy plane than
  half of that plane's noise, because an honest average cannot. Both honest rules pass on all four. 13
  of the 14 impostors fail on all four. The one that passes adds a little noise. It was elected at 0 to
  6 % of blocks and changed next to nothing. My line written before the run said "all 14", so by the
  letter it failed.
- **Admission is not enough against harm.** Asked about the contrast floor on kernels' seven regions, it
  refuses the scarab, where the floor harms most (error on healthy skin times 1.34). It lets the weevil
  pass (times 1.08, the line is 1.1), where the floor also harms (`floor-admission.py`; MEASURED).
- **The election itself is still only a lead.** Here the honest rules won 97 to 100 % of blocks, so
  voting changed nothing. On kernels' weevil and scarab it helped, but its judge was also its voter.

So the design is a **court with an order**, and no number called "truth":

1. **Admission**: healthy skin, and "too good to be true". A machine's no is final here for wider use.
2. **The bill**, scored by a witness that the rule does not feed. A rule that likes contrast may not be
   scored by contrast alone. The bench knows both and says so.
3. **The person**, at the places where the rule acts most and at the oddest. His click is a case.
4. **The next animal**, by the watch. No subject that a choice was made on may decide its scope.

The election stays on paper until stacks nobody has used have been tried.

**One gift from the probe.** The doubt map needs every plane, which would mean reading 32 GB again after
each render. Asked of the *kept planes only* it ranks as well: 0.985, 0.964, 0.987 and 0.976 against
0.985, 0.966, 0.987 and 0.963 (`alibi-from-front.py`, block by block; MEASURED). And one of its two
known holes closes: a wrong plane taken whole has a perfect alibi among all planes (0.00), and a bad one
among the kept (1.01 to 1.25), since a better plane had beaten it. The copy keeps its alibi, so
admission stays. In the strict form, without the sharp plane and its neighbours, the kept planes do
worse on the second beetle (0.63 and 0.68 against 0.78 and 0.77). So this map is for finding places, not
for judging rules.

### 3.3 The seeds that died, and what replaces each (probes of the notes)

| Seed | Why it died | In its place |
| --- | --- | --- |
| A doubt map from a family of rules | It finds only what a member already suspects: 0.81 and 0.70 before haze was known, no better than "is something bright near?" (0.86, 0.87). One family pointed the wrong way (0.33). MEASURED, B | **Ask the frames**: the alibi. Rules only for a named suspect |
| The fold elects light like focus; glare is chosen away | Contour lines, and a picture that no lamp gives. On a metal-like shell the glare *is* the colour. ARGUED, D | **Choose the light before the frame** from the shape, or **mix it after** with one weight a lamp |
| Counterfactuals from the strongest few planes | Section 3.1 | **Kept planes** for search, **refold** for the exact answer |
| A new array language | A parser, an editor and teachers, for nothing. ARGUED, K | **Plain Rust over an unknown type** |
| Changes sorted by size; bisect as main tool | Size finds the large, not the wrong. ARGUED, H | **Unseen first, the oddest of a kind**; the index names the entry for **B** |
| A guard fitted on one animal carries to the next | Failed on 4 of 6 trials; the best guard was an exposure. MEASURED, K | **Carry the judge and the cases**, not the number |
| Glare parted "by physics" | Needs two polariser states and a skin that scatters. ARGUED, D | A test of four frames first |
| "The picture must look as it did" as the test of a new engine | It fires at 40 to 100 % of places. MEASURED, H | Equal hash first; else **which of the two he chose is it nearer to?** (UNVERIFIED) |

### 3.4 Rules for whom? (argument)

Ledger binds the agent and never the owner's hand. Lab and kernels want gates run by machines. They
speak of different acts. **Limits** are about one photograph. **Gates** are about wider use.

| Act | Agent | Owner |
| --- | --- | --- |
| Breaks a limit on this photograph | Lands *off*, with the number. It may argue once, with a picture | Lands. The limit is marked "set aside here" |
| Uses a patch here, or on this photograph | Free. No gate, no question | Free |
| Lets it act on his later stacks | After the watch has scored it over 3, and he said yes once | Free. The missing evidence is printed beside it |
| Makes it a default for everyone | Admission, a new subject, an independent reviewer, equal bits, rule 51, rule 57 | The same. Here the owner also needs the evidence, since others will rely on it |
| Moves, lights, switches, deletes, sends | Only within the session's limits, kept **by the host**, not by the agent | Free. Only the caps that the existing hold programs keep stay as they are |

Limits can come from him without being written: after a few refusals the agent asks "You turned down
three that dimmed glints by over 5 %. Make it a limit?"

### 3.5 What is honest? (probe on the arithmetic, argument for the rest)

Four proposals: a class for each pixel, shares of light, a class read from the kernel's text, and
hatching with a jury. They answer four different questions, so all are needed once each.

**The account.** The same kernel text is read once more, with a value that carries its light *and* the
part of it that each source put in: captured, set to black, taken from elsewhere, other light, drawn,
added. It also carries **who had a vote**: light that went into a weight or a choice and shows in no
part.

- **Parts** are ledger's shares. They pass through a resize with the size of each weight.
- **The operation** is kernels' class: only sums with factors of 0 or more (*chosen*), something
  subtracted (*mixed*), a number of light from nowhere (*added*). The total of the factors goes with it.
- **The vote** is this proposal's addition. It closes the gap between the two. Relief is "chosen" by its
  text and no drawn light shows outside the patch, yet a drawn patch moves its neighbours through the
  measurement.
- **The dye** checks it. Change the light of one source, run again. Every pixel that moves must carry a
  part or a vote of that source.

Tried as one small type on eight kernels and a made picture (`shares.py`; MEASURED, arithmetic only): no
pixel moved without an account in seven kernels, and the eighth, which hides a vote on purpose, was
caught at 64,960 pixels. With Relief measuring everything, 576 drawn pixels moved 2,271. Told to leave
drawn pixels out, 576. Hence the rule **drawn pixels never vote**. The type can enforce it.

**The jury** limits what may be drawn. Blur the drawn patch to each plane by the measured disc law and
compare with what each plane captured. One plane that disagrees by more than its noise refuses it. It
cannot prove a patch right. It can say "measured down to 40 px, drawn below".

**The marking** is for people. At plate size nothing shows. At full size a drawn area carries a fine
ruling, as restorers of paintings do. On the plate a small hatched square stands beside the scale bar
while anything in it is drawn. **The way back** is the underlay: the exported file holds the captured
pixels beneath, 733 kB for 40 heals in a file of 26 MB, and two AVIF decoders gave the same picture as
before (MEASURED, H).

**Out of the door:** the history signs the account. The export resizes it with the picture, writes map
and underlay in Strehl's own box, writes outline, actions and source type as Content Credentials for
readers that exist, and prints the square. A trained model cannot be read as a kernel, so all it makes
counts as *drawn* until shown otherwise.

### 3.6 The project's own rules (argument)

Each needs the owner's word. Section 9 has the sentences.

## 4. What the lanes would look like on it

### One rule, from the hunt to everyone else

The haze rule of this month, as it could have run. Commands are proposals.

**Hunt.** `strehl hunt <stack>`. The bench reads the doubt map, joins white blocks to places, and shows
each at four times its size, salted. At native size one agent's eye found 6 of 18 planted lines and at
four times 17 of 18 (MEASURED on one judge, B; size and crowding changed together). The record says: "24
places. In the same look 7 of 9 planted discs were found, 2 of 9 lines." (Invented numbers.)

**Ask the place.** `strehl why 4431,3248` gives the receipt: planes 50 to 79 give -380 DN, 110 to 119
+193, and the clamp lifts -106 to 24. (Real figures, S.) That is the older fault that the rule later
uncovered.

**Try.** The agent writes the rule as a Python line for the kept planes, then as a patch. The bill comes
back with the best and worst ten places, on this stack and on all kept ones.

**Trial.** One file with the question, arms, judges and lines:

```toml
trial = "haze-rule"
arms  = ["default", "patch:relative-evidence"]
where = ["cyphogastra:p1", "dragonfly", "sealed:2 kind=wide"]
judge = ["detail-error@at-risk", "detail-error@healthy", "too-good", "worst-place"]
pass  = ["detail-error@at-risk <= 0.6 of default on every subject",
         "detail-error@healthy no worse by 0.01"]
spend = { device_min = 20, human_looks = 2 }
```

The bench refuses the lane's first judge, "texture kept", before the first run: it calls evidence from
40 planes away an improvement (0.70 against 0.40; MEASURED, B).

**Build.** The patch goes into its socket. The bench prints class, cost, equal bits on both folds, and
the broken copies its tests miss. In the photograph it is on at once. That needs no gate.

**Review.** A second agent gets patch, question and sealed data, not the claim. It writes its own answer
before the envelope opens. Now and then the bench gives it a broken patch, and a review that passes that
is void. It must choose again whatever the author chose.

**Promotion.** The patch is watched on each new animal before any agent has seen that animal. It stakes
nine to one on its own prediction: a pass multiplies its score by 1.9, a failure by 0.1. Under 1 it
stays with its photograph. Over 3 it may be offered for this kind on this rig. Over 20, which takes five
animals without a failure, it may be offered as a default. On the Sternocera all five false green
patches stood in the worst 8 % of the doubt map (MEASURED, B). The watch would have shown them in the
hour that animal landed (ARGUED). The failed places become cases.

**Upstream.** The agent speaks once, when the score passes 20, or when a case shows a fault of the
shipped engine:

> "This helped on five animals and harmed none. Others could use it. Look?"

Behind it lie the patch with its tests, the cases cut small and shown to you as the exact pixels that
would leave, the record with its failures, a review by an agent that did not write it, a scan for paths,
serials, places and names, the statement that no forbidden source was opened, and the licence. You press
*Send* or *No*. A no is kept. At the other end the project's bench runs the cases, then watches the
patch on its own animals. One more score comes back. **You offer evidence with the code, so a maintainer
can check it without trusting you.**

### Four lanes, replayed on paper (note: lab, section 11)

| Lane | Typed | Caught earlier | Not caught |
| --- | --- | --- | --- |
| `qf-hazerule` | the trial above; `why`, `graft levels` | The judge that praised a wrong depth; a missed line from a rounded number; the false patches, on the next animal | The base weighed twice: only a reader of the code saw it |
| `qf-darkskin` | `trial size-rule where seen:3, sealed:3 kind=close-up,wings` | "Fitted, 8 of 8" printed at the start; a ground check that began 96 px from the animal | That skin and gap can have equal size. A new animal showed it |
| `qf-sternocera`, stage C | `dose step 8 24 48 96 on pass:B` | "13 %" that was one arm's placement; arms restored by unequal amounts | That the subject was shallower than planned. **The draft** catches that (director) |
| `qf-hotsites` | `trial hot-sites arms default, patch witness pass:B dark:day0` | A second render that differed from the first; a cost line that left out 267 groups | A wrong reading of "blacker ground" |

Of 24 confessed errors, 14 would have been caught earlier, 4 in part, 6 not (ARGUED, by the note's
author). The six needed someone to doubt the *question*. The system frees that person's time and does
not replace them.

Time: over five lanes' ledgers 60 % of 1,106 minutes was waiting for the device with nothing running
(MEASURED, B). Questions answered from kept planes need no device. How much of the 60 % that removes is
not known.

**What else moves over.** A hunt's places, a review's crops, a lane's confessed faults: all are cases.
Four cases met nine settings of a rule in one second (MEASURED, B). A case is 0.7 to 18 MB where a stack
is 32 GB. The fifth place refused to be cut, and the program said so.

## 5. What the agent can do to a picture

It may use any slider, or write its own code. These are what is worth building, in order of use.
"Account" says what a pixel counts as afterwards.

| Tool | What it does | Account | State |
| --- | --- | --- | --- |
| **Aim** | The agent states what must become true and what must not move: "thorax at 20 to 40 of 255, ground exact black, glints within 5 %". A solver finds the least change, or names **the limit that stops it**: "2 % of it holds no light. Move the lamp" | as its parts | ARGUED, D |
| **Masks from the stack** | This part, this depth, this slope, this lamp. The outline comes from depth, not from the picture's light: on a black animal the light's outline took 3,280 glints for crumbs (MEASURED, D) | none | outline needed first |
| **Contrast by size** | Fine, middle, coarse, each held to the noise | mixed | ARGUED |
| **One glint at a time** | Its own plane shown beside it. Shape, strength, or left alone | captured | glint layer exists |
| **Colour rail** | With three or more lamp angles, one control moves a shell along its *own* colours and nowhere else | captured, or other light where it varies | ARGUED, D |
| **Light mixer** | One fader a lamp. One weight over the whole picture is a photograph that could have been taken. Weights that vary are "other light" | captured, or other light | needs two light states |
| **Dust with a witness** | Blow, shoot the few planes again: what moved was dust. It is filled from the second pass | captured | ARGUED, D |
| **Behind the fibre** | A region folded from planes past a thin fibre | captured, softer | region folds exist |
| **Heal** | As today | elsewhere | exists |
| **Rule here** | A patch in a region: two folded results joined, never a faded rule | chosen | a second fold of that region |
| **Ground, Keep and Black** | Where the key may not go, where it must | set to black | proposed by `qf-darkskin` |
| **A family of plates** | The whole animal, the face, one texture: each a named entry with a sentence saying what it shows | none | Plate holds one frame |
| **Draw** | Fine texture where no plane peaks (at most 8.5 % of one body, much of it plain shell), under the jury | drawn | last to be built |

**Never drawn, in any plate:** a feature that names or dates the animal, glints, a scale bar, a label. A
missing leg only in a plate named as artistic. The two halves of one beetle agree in form and not in
texture (0.06 to 0.13, as a wrong place; a planted twin 0.92; MEASURED, D), so a mirrored half can give
a shape, never a skin.

**The marked grave.** The agent's first try at editing by parts evened 868 pits on a thorax. Its number
improved from 2.2 to 1.3 stops. **The picture got worse**: the sparkle died (MEASURED, D). An agent that
keeps an edit because its own number improved will do this all day. So no measure is a goal to push up.
A list of plate faults (cut, tilted, too dark, crumbs) is for finding faults, and no line of it says
"beautiful". That is yours.

**Learning what you like, without a questionnaire.** The agent writes down its guess before it asks,
sealed. After 8 right of the last 10 in one kind (ground, glints, framing) it stops asking in that kind.
One reversal brings the questions back. Your third answer, "no difference", is the most useful: it stops
work. An undo counts too.

**Light, before Develop.** On a mirror-like shell no tone tool brings back 8 stops. A lamp does. For the
one beetle measured, by a model that explained its two reflections (0.95 and 0.85; turned head to tail
0.45 and 0.37): today's two spots show 2 % of the wing cases, the planned panels at 35 degrees 58 %, at
55 degrees 73 %, and *one move of the panels at one pause* 80 % (MEASURED on the depth map, not
photographed; D). The seam of such a move is a real risk: 37 to 50 % of the cells near the cut are lit
on one side of it only.

## 6. What is new, and how far that was searched

"New" means: not found in one to three general web searches for each topic. Titles and abstracts were
read, seldom whole papers. **That is weak evidence.** Patents were not searched properly for anything
here.

| Claim | Search covered, and nearest find | Not covered |
| --- | --- | --- |
| **Kept planes**: a photograph's merge that keeps every plane a family of rules could elect | Four searches (one by this note). Deep images in film; explorable volumes; skylines in databases. Fusion papers hold back unsure pixels, and none keeps candidates for a later rule | Patents; products' internal formats |
| **The doubt map**: judge a fusion by whether one source explains light and detail together | Two searches (one by this note). Structural scores for fusion; halo tutorials that say "find the frame" | Medical and satellite fusion in depth |
| **Impostors before judges**: a measure must first reject a set of wrong pictures | Two searches (one by this note). Papers that lower quality step by step and check that a score falls. None uses a copy of the sources as an impostor | Test practice of standards bodies |
| **A measurement is an entry**; **seen since it last changed** | The first had no search. The second: one by this note, on editors and agents. Editors mark settings as stale, code review marks files as viewed, slide viewers record what was viewed (a patent) | Photo editors' patents |
| **A click becomes a rule with its bill** | One search. Repair of queries from a complaint is KNOWN | Interactive segmentation |
| **An account from the kernel's text, with votes, checked by a dye** | One search each for class and dye. Taint tracking in programs and layer attribution are KNOWN | Programming-language literature on provenance |
| **The underlay**: captured pixels under edits, inside the exported file | Three searches (two by this note). Editors keep the original in their own format. Content Credentials name the earlier version and were not seen to carry its pixels | Older JPEG extensions; patents |
| **Light that follows the focus**, planned from the stack's own shape | Four searches (one by this note). Planned light for parts with a drawing; **a patent (US 12,504,615) on several light patterns at each focus position**, whose claims could not be read here | Microscopy patents |
| **The rehearsed ask; last call; the first touch calibrates** | One or two searches each. Coaches for phones, re-photography, surgical sound | Robotics, theatre |
| **A plane taken out of a finished merge, equal in bits** | Exact sums and removable sums are KNOWN, apart from each other | Numerical libraries' patents |
| **A patch that is watched one scope wider and stakes on itself** | One search by this note. Shadow runs and staged roll-out of agents' tools are KNOWN, betting scores too. The two together were not found | Medicine's adaptive trials |

**Known, and simply used:** printing one kernel for many processors, mutation testing, delta debugging,
OpenSSH signatures, trust at first use, acceptance sampling, copy-on-write memory, hatching by
restorers, flash matting.

### Patents to read before something ships

I am not a lawyer, and this is not advice. For the project's owner to pass on:

1. **US 10,878,025** (now with Fujifilm Healthcare Americas by the listing; shown as active; adjusted
   expiry in January 2038). Its independent claims speak of whole slide images: recording a trail of the
   fields that were viewed, mapping them onto the slide, and showing the portion viewed at each
   magnification. Read through a summary, not in full. **The seen map** records what was on screen since
   the last change. It keeps no trail and shows no portion by magnification, by design. Someone
   competent must read the claims before a build with **N** is released.
2. **Comparing a fast kernel with a reference while it runs.** The kernels note says such patents exist
   and names none. Search before the *audited* grade of native code is built (step 10). Nothing before
   it needs it.
3. **US 12,504,615** and US 4,706,168 (a ring light coupled to its focus), before a capture mode with
   switched lamps.

## 7. Sharing and trust

**One idea: trust is only about code, and only when it must run.**

- **Opening a stranger's stack asks nothing and runs nothing.** Edits made with Strehl's own operations
  are data; your engine makes them. What needed the author's code shows its kept pixels. So the picture
  is whole before any question.
- **The question comes when that code must run**, for example after you changed the light beneath it.
  Once, for this author: his fingerprint, what the code is for, whose other code comes along, and a
  field for the name *you* give him. Afterwards that key never asks again. The same name with another
  key does, loudly.
- **Your own agent is never asked about.** Each Strehl makes a key silently at its first entry. What was
  made here is signed here. An agent on another machine gets a key for a day.
- **The method exists:** OpenSSH signatures with certificates. An optional personal key vouches for your
  PCs, and a lost laptop can be taken out. Nine cases out of nine came out right with throwaway keys,
  among them the lost laptop, a changed letter and a signature made for something else (MEASURED, H).
- **What a signature cannot say:** that a human did it. An agent that runs as you can use what you can
  use. `hand` is a record against confusion, not a proof.
- **Before trust, a spot check.** Both folds give equal bits. So your Strehl can remake the author's
  work at places *it* draws. Develop is remade whole in 1.3 s. For the fold it needs the raws.
- **Trust is not laundered.** A stranger's note can steer your agent. So whatever an agent writes after
  Strehl handed it foreign text carries "after reading moth-bench". It asks and blocks nothing. It
  travels.
- **Trust is not safety.** The first proposal's finding stands: no sandbox tried contains foreign native
  code on every system. *Trust* means "I would run this person's program".

**What people can share, by what it costs them.** A **judgement** (two crops and which was chosen, about
0.6 MB, no code), a **case** (a few planes of 256 px), a **patch**, a whole stack. The first two help
everyone's engine and need no trust. That is the wheel to start first, since a stranger with a moth can
turn it on his first evening. Each is still a piece of somebody's picture. It leaves only when he
presses *Send*, with the exact pixels before him.

**Another rig.** The draft reads a folder of seven frames from any camera. An ask is a condition with a
meter, and it is offered to whatever can meet it: a motor, a plug or a hand. A rig that gains a motor
loses an ask. No part needs a motor.

## 8. Build order

I changed the root's starting point in five places, for these reasons:

- **"A measurement is an entry" moves into the first step.** The ledger note puts it later. With Relief
  on, one cleared dot changes half the picture, so after every dot half the picture would be unseen and
  **N** would be useless.
- **The bench is one step, not two.** Kept planes, doubt map, cases and salt read the same dump, and the
  doubt map can be asked of the kept planes (3.2).
- **`strehl light-plan` moves up.** It needs no engine change, and a purchase waits for its answer.
- **Four single frames** with the lamps moved come before anything else about light. They can refute all
  of it.
- **The outline of a dark animal gets its own step.** Drafts, masks from the stack, `light-plan` and the
  check of a plate all rest on it, and today's covered 23 % of the frame for a beetle that fills 67 %
  (MEASURED, R).

Sizes are what a step touches. The notes guess days; none of those guesses has been tested, so they are
left out.

**First group: no change to the merge.** Steps 1 to 4 do not wait for each other.

| | 1. History and the walk |
| --- | --- |
| Build | Entries beside the unchanged recipe file; undo for each hand, without a limit, kept over a restart; fitted measurements pinned; a read-only Changes tab; the seen map and **N** |
| You can | Press Ctrl+Z and get *your* last act back. Walk what the agent changed. Today 65 changes by an agent wipe out your undo (VERIFIED, H) |
| The agent can | Work while you work, with a reason on every change |
| Cost, risk | `edit-workspace.rs`, `app-history.rs`, the viewer. Smoothness measured before and after. A pinned measurement can go stale; its row must show the drift |
| Stops it | 150 real edits and 12 planted faults: the walk must find 9 of 12 in no more time than a list. If not, history and undo stay, and **N** goes. Needs decision 6 |

| | 2. `strehl peek` and the last call |
| --- | --- |
| Build | A folder of frames in; draft, outline, cut sides, lean, mirrors against skin out. One page. No host change |
| You can | Never again start a long capture of a cut animal unawares. Works on any camera's folder |
| The agent can | Judge a plate before the capture; know whether to ask |
| Cost, risk | About 400 lines of probe to rewrite. Two dark beetles so far: agreement 0.99 and 0.94 from seven frames, 8 of 8 and 4 of 5 cut sides (MEASURED, R) |
| Stops it | Two subjects its author has not seen, cut sides marked by eye first. More than one in five faults of the finished plate missed: it stays a preview, not a condition |

| | 3. The bench over dumps |
| --- | --- |
| Build | A writer that turns a dump of placed planes into kept planes (all twelve sites), and a reader of about 200 lines of Python: `why`, `decide`, `bill`. On it the doubt map, admission, cases and `look` with salt |
| You can | See the layer "no photograph agrees". Click a wrong place and get two planes to choose from |
| The agent can | Try a merge rule on several animals in seconds, with no build, lock or queue |
| Cost, risk | Scripts and one small program outside the product. Disk: 2 to 4 GB for a whole picture (DERIVED); the dumps at hand cover rectangles. It ends at the fold; restoration follows and can change the verdict |
| Stops it | It must find the haze review's result again, with its 4 % guard, *without being told*. And a rule that wins on kept planes must win in the finished, restored picture, on masters that exist. If the second fails, the bench searches and never judges |

| | 4. `strehl light-plan`, after four frames |
| --- | --- |
| Build | First four single frames at one plane, lamps moved between them. Then a command: depth map in; share of the shell shown by these lamps, by a described pair, by the best pair; a drawing for the phone |
| You can | Set the height of the panels before they are fixed. Know that one move at one plane buys more than any slider |
| The agent can | Ask for a lamp position with a number behind it |
| Cost, risk | Four frames of rig. About 300 lines of probe. It serves smooth, shiny animals only and must refuse others. The outline was drawn by hand |
| Stops it | The reflections must appear within 15 degrees of the prediction. If not, all plans for light wait |

**Second group: the merge opens.** These need steps 1 and 3.

| | 5. The outline of a dark animal |
| --- | --- |
| Build | Find why the product's outline failed; an outline from depth and capture, with cut sides and margin |
| It gives | Exposure advice about the whole animal, masks for Develop, plates judged honestly. The light's outline took glints for the animal |
| Stops it | Five subjects of five kinds against outlines drawn by eye. If the stack cannot give it, the person draws it once on the draft and everything downstream uses that |

| | 6. Patches: the kernel crate and the evidence socket |
| --- | --- |
| Build | The type, the sixteen lanes, the recorder, the printer; one socket in the level kernel on both folds; one command that takes a patch and a region and gives two crops, account, cost, equal bits, broken copies |
| You can | See a new merge rule at a place, as two pictures and a switch |
| The agent can | Change the merge itself for this photograph, at the engine's speed |
| Cost, risk | Touches both folds. A fault in the printer breaks all kernels at once, so it needs its own tests |
| Stops it | An empty socket must leave the shader's words unchanged. Then print the level step and the gather: over 5 % slower on the device or 10 % on the processor on a quiet PC, and only kernels without neighbours move over |

| | 7. Kept planes from the engine |
| --- | --- |
| Build | The fold writes them itself, behind a switch |
| It gives | Every new stack can be asked. Past stacks one by one, while the PC is idle |
| Cost, risk | 5 GB of device memory for twelve sites by the first note, perhaps twice that on a dragonfly (DERIVED). Unknown time |
| Stops it | Over 2 ms a plane, or over 5 % of places marked as overflowed: then a second pass while idle. That costs another read of the raws and nothing in the render. Needs decision 1 |

**Third group: Develop, honesty, people.** These need steps 1 and 5; the account also uses 6.

| | 8. Limits, holds, Aim, plates |
| --- | --- |
| Build | Exact limits (black ground: 7 ms for the whole picture, MEASURED, H); **X** and **H**; a goal with limits; more than one plate; blind pairs; sealed guesses |
| It gives | The agent develops a beetle by itself, and you correct it by looking |
| Stops it | On five animals you choose between the agent's plate and yours, blind. If yours wins at four or more, the agent prepares and does not finish |

| | 9. The account through export, then sharing |
| --- | --- |
| Build | Parts, operations and votes; the dye as a test of every operation; the underlay; the square on the plate; then keys, signatures and the trust sheet |
| It gives | A file that says what it is, and gives back what the camera saw. A first stack shared with a friend |
| Cost, risk | A last pass over the AVIF. A picture host can strip any box; the square stays |
| Stops it | The dye: one operation with unaccounted movement keeps the feature off. Signing waits until somebody really shares a stack |

**Fourth group: machinery, once the hand-made form has proved itself.**

| | Step | Stops it |
| --- | --- | --- |
| 10 | **Watch, score and scope** as machinery; upstream offers; native code audited by sampled tiles; the certificate of a graphics card | A patch promoted by hand from step 6 must have helped on a second animal. If none has after five animals, promotion is not worth a machine |
| 11 | **Asks with meters, bookmark, session limits on the host** | One turn of a sturdy specimen by sound: depth within 15 % of the promise, back within 0.5 degrees and 10 px. If not, an ask is a hint |
| 12 | **Two full passes** with lamps high and low, cut together afterwards. Then light that follows the focus, the mixer, skin told from ground by a lamp | Joined cells further from the better pass than the passes are from each other; or stray light less than a third lower |
| 13 | **Draw**, with jury and hatching | A patch from another place on the shell must be refused by the jury, on three animals |
| 14 | **Exact sums** | Its worst case on the device, not yet timed. Decision 8. Today the refold answers the same question in 0.18 s |

Step 11's session limits can come earlier. The last long session kept them in one agent's own script of
46 KB, and the next agent will copy it. The existing hold programs keep their own rules. Nothing here
touches them.

**If only three steps are ever built,** they should be 1, 2 and 3. They need no graphics code and mend
three things that went wrong this month: a lost undo, a cut animal, and lanes that waited.

## 9. Sentences to change in the project's rules

| Rule | Today | Proposed | Why |
| --- | --- | --- | --- |
| Aligned volume (AGENTS, engineering) | "Never materialize an aligned-frame volume" | Add: "A file of kept planes is allowed. No stage of the merge and no export may read it." | It holds 4 to 11 % of a volume's entries on stacks of over 100 planes, and 21 % on one of 64 (MEASURED on crops). The rule guards the render, which never sees it |
| Rule 52, cache keys | The running binary's hash | Add: "Questions may be answered from a file made by an older build, keyed by its inputs, after 300 tiles drawn by lot were folded again and all agreed. The answer says so." | Else each build empties 50 stacks. 300 equal tiles mean at most about 1 % differ, at 95 % (DERIVED). Renders keep the rule |
| Native crops | Judge native crops | Add: "Search at four times, whole pixels repeated. Judge whether it *matters* at native size and at the export's size." | 6 of 18 against 17 of 18. One judge, so repeat it with three agents first |
| Rules 50, 51: "off" | Shown by renders | Add: "For kernels, by an equal hash of kernel, printer and compiler. For everything else by a render." | The hash covers all inputs; a render covers one |
| Decision record on plug-ins in the merge | Refused as slow and not comparable | Reopen for kernels in sockets, both folds, named by hash in every picture's record | Speed and bits were measured. Loaded libraries in the merge stay refused |
| Exact sums | Merged bytes fixed | Nothing now | At most 0.5 DN, once, with the owner's word |

The one-click rule for a region does not touch "a regularised selector is still a selector": the fold
still averages. The copy is in the list of impostors so that it can never be promoted.

## 10. What could make this not worth doing

- **Nobody looks.** If the walk does not find bad changes, "everything can be undone" is true and
  useless. Step 1 tests it first for that reason.
- **The verdict changes after the fold.** Kept planes, doubt map and patches all speak of the merge.
  Restoration, glint layer and tone follow. A rule can win here and lose in the picture. Tested in step
  3, not known today.
- **Too much instrument, too few pictures.** Fourteen steps can eat a winter. This month's best gains
  came from looking at one place for a long time. Each group must change a finished plate, or the next
  group waits.
- **An agent that polishes.** 868 evened pits and a dead sparkle. Limits, impostors and the third answer
  are the guards. None of them knows what beauty is.
- **The rare thing is new animals, not computing.** Scores need subjects nobody has used. Five beetles
  from one desk are not five independent draws. Wider scopes will be slow, and should be.
- **One rig, one person, dark shiny beetles.** The light plans help smooth shells. Drafts were tried on
  two beetles. The kept planes were tried on crops of six stacks.
- **The code gets a second shape.** During step 6 the engine lives half in kernels and half by hand. If
  the printing test fails, that is where it stays.

### Not settled

1. Whether the front of kept planes can be made inside the fold at a fair price.
2. Whether planted faults measure an eye for real ones. Test: this month's missed faults, hidden among
   clean crops, three agents without a brief. Within a factor of 1.5, or salt is cut from real cases
   only.
3. Whether the fold can choose planes at all when the light changes from plane to plane.
4. Whether a person can turn a pinned insect by ear and bring it back.
5. Whether the election, or any vote of a stack on a rule, helps on an animal nobody has used.
6. Whether "which of the two is it nearer to" tests a new engine better than likeness does. No such
   judgement is stored yet.
7. How far the restoration moves the edge of a region folded by another rule. The first proposal's
   review found it can switch itself off there.

## 11. What stays of the first proposal

**Stays:** a region is folded twice and joined, never faded. Its review's figures for loading and
folding a region. Edges on the 128 grid. Free code runs in a process of its own. Opening never runs
code. "Re-shoot" as an answer.

**Goes:** *It proposes, you accept.* The owner wants the agent free and the work reversible. *No formula
runs inside the merge*: a map of 0.2 GB, frozen to one stack, against a patch of a few lines. *Repairs
are the unit of work*: the case is. *No drawn pixels.* *Tools admitted by checks and a yes*: a yes says
that it looks good here.

## 12. Where the figures come from

Every figure was measured by the person who designed the part, on a shared PC, mostly once. No
independent reviewer has seen any of them, except those marked "first proposal". Speeds compare arms of
one run. They are not rule 51 timings.

| Letter | Note | Subjects its main figures rest on |
| --- | --- | --- |
| S | [substrate](agent-toolbox-2/substrate.md) | One jewel beetle, two rectangles, four green sites |
| H | [ledger](agent-toolbox-2/ledger.md) | Two masters for reach; four for old against new; 23 recipes; one export |
| B | [lab](agent-toolbox-2/lab.md) | Two jewel beetles, four rectangles; one agent's eye; five lanes' ledgers |
| K | [kernels](agent-toolbox-2/kernels.md) | Regions of five stacks; one graphics card |
| D | [light and Develop](agent-toolbox-2/light-and-develop.md) | One jewel beetle's depth map; no new photograph |
| R | [director](agent-toolbox-2/director.md) | Two jewel beetles, one rig |
| none | this note | Named at the figure; dumps and tables of the above, read only |

Two of the notes' failures should be kept in view, since they are cheap to repeat: made animals (glints
moved onto dark skin) warned that the haze rule was risky and did not show its real fault, and keeping
only every third plane made a map of doubt that pointed the wrong way, since restoration depends on the
number of planes (both MEASURED, B).
