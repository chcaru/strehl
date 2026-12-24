# Review of the second toolbox proposal: the evidence and the engineering

**Verdict: fit to put to the owner after the changes of section 10.** The central claim, that another merge
rule can be answered from kept planes, holds and holds wider than the proposal shows. Three things do not
stand as written: the admission test, the size of the kept file together with its accuracy, and the
sentences about "the contrast floor", which are about two different rules.

Under review: `impl/tb2-synthesis` at 5a8fb6cd7. Reviewer's branch: `impl/tb2-review-evidence`. Scripts,
tables and crops: [evidence/](evidence/). All figures are MEASURED by this review unless marked. Everything
ran on existing dumps and masters, read only, on the processor. No stack was rendered. Nothing here is a
timing.

## 1. Kept planes (section 3.1): the claim stands

`evidence/front-again/` is the synthesis' probe, unchanged but for one path. On the close-up it gives the
synthesis' figures again to the last digit printed (0.3708 % against the device). `bin/more.rs` is the same
fold with more rules and with every picture written out, run on the five crops of the synthesis and on ten
it did not use: two new animals (a butterfly, the green scarab) and further places of the first five.
Tables: `where-off-seen.txt`, `where-off-unseen.txt`, `sum-up.txt`.

*Off* is the synthesis' own count, its line 0.5 %. *Turned*: blocks of 16 px whose verdict against their own
sharp plane (detail error 0.1 better or worse than today) differs between kept planes and all planes.

| Rule | Most off, of 15 crops | Crops over the line | Verdicts turned | Tried by the synthesis |
| --- | --- | --- | --- | --- |
| Contrast floor (the synthesis' form) | 0.164 % | 0 | 0 of 2,381 | yes |
| Haze rule | 0.131 % | 0 | 2 of 2,516 | yes |
| Haze rule with a contrast floor of 4 % | 0.112 % | 0 | 1 of 2,555 | no |
| Contrast alone decides | 6.1 % | **15** | 238 of 4,815 | no |
| Evidence smoothed over 5 x 5 places | 11.4 % | **15** | 76 of 3,066 | no |
| Evidence of the level alone, not pooled | 10.0 % | **14** | 353 of 1,576 | no |
| Exponent halved | 7.4 % | 9 | 4 of 432 | yes |
| Gate half as high | 8.5 % | 6 | 14 of 98 | no |
| Evidence averaged with the planes beside | 3.2 % | 6 | 2 of 18 | no |
| Finer levels counted alike | 3.5 % | 3 | 10 of 332 | no |

**What could have shown the opposite, and did not.** The count is over all places, and a rule wins at few.
So the error was looked at only where the rule acts: for the floor and the haze rule at most 0.34 % of those
values are wrong by over a tenth of what the rule did. The worst single error, 502 DN on the dragonfly, lies
in a place where the rule moves the light from 1,481 to 1,867 DN and the kept planes say 1,840. At native
size no difference is seen ([worst.png](evidence/crops/worst.png); left to right today, all planes, kept
planes, 16 strongest; `worst-crop.py` gives origin and transform). The 16 strongest turn 34 % of the haze
rule's verdicts.

**Where it ends.** "Every plane that some sensible rule could still elect" (section 2) is not true.

- The proposal says that the bench must know a rule's family, and names a halved exponent and a love of
  dark planes as outside it. The family is wrongly drawn.
- "Contrast alone decides" is monotone, inside the promised family, and fails on all 15 crops. The margin of
  three is on evidence only. A plane of equal contrast and a third of the evidence is dropped, and such a
  rule would weigh both alike.
- Rules that change the evidence itself fail. The file holds each plane's evidence, not how it was made.
- For the exponent and the smoothed evidence the verdicts hold although the pixels do not. So the kept
  planes can still rank such a rule by blocks. They cannot give its picture.

## 2. The three open points of the conflict

**The close-up's 0.37 % is the edge of the crop.** `close-where.py`, tables `close-where.txt`. The device
folded the whole picture. The probe repeats the crop's border, and coarse levels carry that inwards.

| Distance to the crop's edge, px of the merge grid | Close-up, over 1 DN | Greatest | Scarab, greatest |
| --- | --- | --- | --- |
| 128 to 192 | 31.5 % | 19.4 DN | 0.7 DN |
| 192 to 256 | 25.6 % | 6.9 DN | 0.1 DN |
| 256 to 320 | 8.2 % | 2.4 DN | 0.06 DN |
| **320 to 384** | **0.0 %** | **0.28 DN** | 0.02 DN |

The error is smooth (79 % of its energy survives a mean over 65 px) and hardly follows the light
(correlation 0.07; 0.34 and 0.18 on the two other close-up crops, which fall to nothing at the same
distance). The first proposal's section 2 has the same finding: on the close-up a replay was off by 5.1 DN
at 99 % of values 192 to 256 px from the edge, and by 1.9 at 256 to 320, the worst of its four stacks. So
the probe's fold is the engine's, and the margin of 192 is too small on a bright, soft subject. The
proposal's "0.37 %, at most 7 DN" also hides a stricter figure of its own table: 13.8 % of the values are
over 1 DN. **Consequence:** the bench needs 320 px of the merge grid (640 picture px) round every place it
answers. A dumped crop of 896 has a sound core of 256.

**`level_sizes`.** VERIFIED: it stops under 8 places, so 896 px lose the coarsest level, and the exponents
move with it, since they count from the coarsest. The synthesis' repair is right.

**The kernels probe has the same fault**, on every crop of 896 px (VERIFIED: `data.rs` calls `level_sizes`;
its table for the weevil prints six powers, not seven). It changes no verdict: its floor gives a net of
-1,304 with the level lost and -1,299 with it on the weevil, -3,888 and -3,864 on the scarab
(`floor-harm.txt`).

## 3. "The contrast floor" is two rules, and they disagree

Found while checking the last point. VERIFIED by reading, then MEASURED (`floor-harm.py`).

- **Kernels' floor** takes contrast from the evidence pooled down to each level, and acts at levels 0 to 3.
- **The synthesis' floor** (section 3.1's table, taken from the substrate note) takes contrast from the
  finest detail, and acts at every level.
- The haze review's guard of 4 % is a third: it acts on the haze rule's evidence, not on today's.

Same blocks, same count (net DN x blocks; error on healthy skin; the line for admission is 1.1):

| Crop | Kernels' floor, as noted | The same, repeated here | The synthesis' floor |
| --- | --- | --- | --- |
| Weevil | -1,611; 1.08 | -1,299; 1.05 | **+835**; 1.00 |
| Green-gold scarab | -4,625; 1.34, refused | -3,864; 1.24, refused | **+48,669**; 0.77, stands |
| Close-up | +1,065; 1.02 | +577; 1.02 | +10,716; **1.21, refused** |
| Beetle | +5,324; 1.00 | +5,395; 1.00 | +22,141; 0.98 |
| Dragonfly | +41,678; 1.00 | +33,458; 1.00 | +252,830; 0.97 |

So "it refuses the scarab, where the floor harms most" and "it lets the weevil pass, where the floor also
harms" are true of kernels' floor only. The floor of the proposal's own table helps both animals and is
refused on the close-up.

## 4. The admission test (section 3.2) does not work as claimed

**It was not blind.** VERIFIED in the lab note, section 4, and `ballot.py`. The two lines of the test are
the lab's two best judges. The lab chose them after seeing its table, on the same four rectangles and with
the same 14 impostors, and says so: "it still owes a new animal". `ballot.py` calls its lines "written
before the first run", which is true of that file only. "13 of the 14 fail on all four" repeats the table
the lines were chosen from.

**Two of my six impostors pass on all four rectangles** (`impostors.py`; my line before the run was "at
least two"; the known arms give `ballot.py`'s figures again).

| Impostor | What it is | Detail; nearer (lines 1.1; 0.5) | Elected | Second witness elects |
| --- | --- | --- | --- | --- |
| **three planes** | each block the mean of its sharpest plane and the two beside it: a hard selector | 0.65 to 0.86; 1.56 to 3.10, **passes all four** | 91 to 100 % | 98 to 100 % |
| **hedge** | 0.6 of today, 0.4 of the bare copy | 0.63; 0.70 to 2.37, **passes all four** | 100 % | 94 to 100 % |
| haze on bare skin, hard border | today on texture, the mean of all planes elsewhere | refused, by its seams | 0 % | 20 to 53 % |
| the same, soft border | tried after the first run | detail 1.00: **passes**, it never touches what is read | 0 % | not run |
| wrong blocks made worse; glints pressed | | refused | 0 to 5 % | 0 to 99 % |

- The seams of "three planes" are 1.22 times the steps elsewhere on the hard rectangle (1.00 today and with
  the rule; `impostor-harm.txt`). It is what the project refuses as a merge.
- "Too good to be true" catches one noisy plane. Averaging three passes it by arithmetic: two thirds of the
  noise is over the line of one half.
- **It reads only textured blocks that are right today.** The haze rule passes on the very rectangle where
  its review found five false patches on bare skin. The test cannot see the fault that kept that rule from
  becoming a default. It reads the mean of four green sites, so no fault of colour can fail it.

So the order (admission, bill, person, next animal) is a hope until step one can refuse a selector and see
bare skin. Three cures to try, none tried here: refuse by structure (a rule must be a weight for each plane
and level, so a picture made of blocks cannot be entered); a line for seams; a line for bare blocks against
the planes near the skin's own depth, which the haze review already computes.

## 5. Does a win survive the restoration? Mostly known already

The proposal says "not known today". The haze rule's review left both halves on disk: scores by block before
the restoration for nine rectangles, and the finished masters' scores on the same grid. `restoration.py`:

| Verdict | Blocks | The other side says the same | Nothing | The reverse |
| --- | --- | --- | --- | --- |
| Better in detail before; and after? | 2,975 | 67 % (control 35 %) | 31 % | 2 % |
| Better in light before; and after? | 4,149 | 84 % (control 49 %) | 11 % | 5 % |
| Better in detail after; did the fold show it? | 1,765 | **97 %** | 2 % | 1 % |
| Better in light after | 3,215 | **98 %** | 1 % | 1 % |
| **Worse in detail after** | 37 | **22 %** | 38 % | 40 % |
| **Worse in light after** | 252 | **29 %** | 11 % | 60 % |

**The fold shows the gains of a finished picture and not its harms.** Limits: one rule, four subjects, few
harmful blocks, and two references from different code, so part of the disagreement is theirs. The bench may
propose a rule. It may not clear one.

## 6. The other measures

- **Doubt map.** The headline score is nearly all built in: the map restricted to the one sharp plane, which
  is the truth it is ranked against, scores 0.998 to 1.000 (`alibi-null.txt`). The honest figures are the
  strict ones, 0.88, 0.78, 0.78, 0.77 from all planes. "Is something bright within 6 blocks?" scores 0.71,
  0.52, 0.72 and 0.66 on the same blocks. **On kept planes the strict map has 0.63 and 0.68 on the second
  beetle, which is no better than that question.** The proposal gives these strict scores itself and
  concludes that the map is for finding places. What it lacks is the comparison with the question.
- **Draft outline.** Truth and estimate use one rule. Against three other rules on the long capture the
  seven frames agree at 0.93 to 0.98 on the second beetle and 0.81 to 0.92 on the first
  (`outline-other.txt`). The claim survives, at a lower figure for the first beetle. The count of cut sides
  depends on the rule: 8 or 10, and 5 to 11.
- **Light plan.** The two lamps were read from the two reflections that the model then explains, so 0.95 is
  partly built in. The proposal quotes the control that fell to 0.45 and 0.37 and leaves out the other one:
  left to right, 0.90 and 0.76 against 0.95 and 0.85. "Shown" says where a lamp's image falls. It says
  nothing of brightness, spread or the glare that hides colour. The proposal says "not photographed"; the
  summary of the owner's decision 5 does not.
- **Dye.** It sees a hidden vote that is a mean. It does not see one that is a limit: a lift of the whole
  picture when the brightest pixel passes 600 left 0 pixels unaccounted under the dye of `shares.py`, and
  64,960 under a stronger one (`dye-miss.txt`). This engine votes by gates, clamps and greatest values.
- **Equal bits, engine's speed.** Three kernels that read one place each, on one card, in the designer's
  shader. The proposal says "pieces of the fold". Section 1's "at the engine's speed" does not.

## 7. Costs

**The file.** The size in the proposal and the accuracy in its table belong to two different files. The
table is from numbers as computed. The size is from numbers as stored: contrast and fine evidence in one
byte, coefficients in steps of an eighth of their noise. The substrate note printed what that costs, on one
beetle. `bin/stored.rs`, tables `stored.txt`, on the synthesis' five crops, line 0.5 %:

| Off | Weevil | Scarab | Close-up | Beetle | Dragonfly |
| --- | --- | --- | --- | --- | --- |
| Contrast floor, one byte | 0.02 % | **0.61 %** | 0.41 % | 0.13 % | **1.27 %** |
| Haze rule, one byte | 0.002 % | 0.13 % | 0.26 % | 0.06 % | **0.61 %** |
| Contrast floor, two bytes | 0.001 % | 0.001 % | 0.004 % | 0.005 % | 0.08 % |
| Haze rule, two bytes | 0.001 % | 0.007 % | 0.000 % | 0.004 % | 0.13 % |

**Two bytes cure it**, for about 7 % more room. With them and all twelve sites a whole picture is 3 to 10 GB
plain and **about 1.6 to 5 GB packed** (DERIVED, by the substrate probe's packing of 0.49 on one beetle). The
proposal's 2 to 4 GB is a packed figure and does not say so; the note does. Fifty stacks are 80 to 250 GB.

**The device.** Not measured by anyone. At 20 entries and 31 bytes the open lists hold about 9 GB before any
spare slots, beside the fold (DERIVED). The note's "5 GB" is for ten entries. Its limit of 2 ms a plane is a
fifth to a quarter of the fold's 8 to 11 ms.

**From dumps** (step 3) a whole picture is out of reach: a dump is 13 numbers of four bytes for each place
and plane, 103 GB for 131 planes and 118 GB for 151 (DERIVED). And no program on main writes one (VERIFIED:
nothing in `crates/` writes the files the probes read). They come from patched builds in lanes' scratch.

**Exact sums.** The figures are as the note gives them. No decision hangs on them. Not tried again.

## 8. The rules of section 9

| Change | Sound? |
| --- | --- |
| Aligned volume | In the letter yes. "4 to 11 %" counts entries; in bytes it is 8 to 20 % of a volume of twelve 16-bit sites, and 36 % on the close-up, since an entry has 31 bytes against 24 and coarse levels are kept too (DERIVED). The rule was written against memory and drift between two sources of truth. So add: "nor may a cache, a report or a review's pass line rest on it alone" |
| Rule 52, 300 tiles | Not as written. 300 equal tiles bound the share of *tiles*, and a changed clamp or cap acts at few places. A tile also needs 320 px round it (section 2) and all planes read again. Say: same source hash of fold and gather, or the file is stale |
| Native crops, four times | Sound as a trial. One judge, and size and crowding changed together. Make the rule after three agents repeat it, not before |
| "Off" by an equal hash | Sound for the words of a shader. It does not cover the host's buffers, bindings or memory, and the haze rule's review found a driver compiling again after a change of text. Keep one render and one memory figure for each release |
| Plug-ins in the merge | Too early to reopen on three one-place kernels. Reopen for the evidence socket only, after step 6's printing test |

## 9. The build order

| Step | Useful alone | Remarks |
| --- | --- | --- |
| 1. History, walk | yes | VERIFIED: `commit_edit` keeps 64 whole recipes and drops the oldest. Four pieces of work in one: journal, undo by hand, pinned measurements (Relief, Adaptive, ground key), seen map with **N**. Weeks, not days (ARGUED). Split it: journal and undo first |
| 2. Peek | yes | Smallest step with a certain use. Its outline is its own, so it does not wait for step 5 |
| 3. Bench over dumps | only for rectangles | Needs a supported dump, a margin of 320, two bytes. Its second stopping question is answered in section 5. "No build, lock or queue" is true only of stacks already dumped |
| 4. Light plan | four frames: yes | The command leans on step 5 (outline by hand) |
| 5. Outline | yes | Belongs before 4's command |
| 6. Patches | yes | Its stopping test is the right one. Weeks (ARGUED): both folds, `fold.wgsl` 2,176 lines, `pyramid.rs` 9,560 |
| 7. Kept planes from the engine | after 3 | Largest unknown. Memory first, speed second |
| 8. Limits, holds, Aim | limits: yes | Exact black ground could come at once. Aim is untried |
| 9. Account | after 6 | One dye is not a test (section 6) |
| 10 to 14 | no | Cut from this proposal. Name them as later work |

**No step of the first group changes a picture of the owner's.** Section 10 says each group must change a
finished plate or the next group waits. By that line the first group stops the build. **What is missing** is
one step inside it: take the best rule the bench finds through an ordinary lane to a finished plate. The
haze rule with its 4 % floor is that rule today; section 1 shows that the kept planes answer it on 15 crops.

**Stopping experiments that cannot stop.** Step 3: "find the 4 % guard without being told" is written in the
proposal, so any agent that reads it has been told. Use a new fault and a new animal. Step 1: 9 of 12 planted
faults has no control; add the same faults without the walk and count false calls. Step 9: see the dye.

## 10. The changes needed before the owner reads it, in order of weight

1. **Section 3.2, "Admission before election works".** Say: "Admission catches a bare copy and gross
   faults. It was chosen on the same 14 impostors and four rectangles. A reviewer's average of three planes
   and a 40 % copy pass it on all four, and it cannot see bare skin or colour." In "a court with an order",
   point 1 becomes "a first sieve, not a gate".
2. **Section 3.2, "Admission is not enough against harm", and "On kernels' weevil and scarab it helped".**
   Name the rule: kernels' floor. Add that the floor of the table in 3.1 is another rule, which helps both
   animals and is refused on the close-up (1.21).
3. **Decision 1, sections 2, 3.1 and 8, the size.** "About 2 to 5 GB packed, 3 to 10 unpacked, with two
   bytes for contrast and fine evidence. With one byte, as the size was first worked out, the floor is off
   at 1.3 % on the dragonfly and 0.6 % on the scarab, over the line." 50 stacks: "80 to 250 GB".
4. **Section 2, "every plane that some sensible rule could still elect".** Say: "every plane that a rule
   could elect if it weighs today's evidence, tempered by contrast". Add to the limits of 3.1: rules on
   contrast alone, on smoothed evidence, on evidence made another way or a lower gate are off at up to 11 %.
5. **Section 3.1, the close-up.** "Unexplained" becomes "the edge of the crop: nothing is over 1 DN from 320
   px inwards". Say that the table is for four green sites before the restoration.
6. **Section 10 and step 3, "not known today".** "For one rule on four subjects the fold showed 97 % of the
   finished gains in detail and 22 % of the finished harms, 98 and 29 % in light. The bench may propose and
   may not clear."
7. **Section 2, the doubt map.** Lead with the strict scores (0.77 to 0.88) and say that a map which knows
   only the sharp plane scores 1.00. In "One gift from the probe", after the strict scores it already gives,
   add: "no better on the second beetle than asking whether something bright is near (0.72 and 0.66)".
8. **Section 8.** Step 3 says that the dumps at hand cover rectangles. Add that no program on main writes
   them, so a new stack cannot be asked before step 7. Say that the first group changes no plate. Add the missing step (section 9 here). Move 10 to 14 out.
9. **Section 9.** Rule 52, native crops, "off" and plug-ins as in section 8 here.
10. **Section 5, light.** Add the left to right control (0.90 and 0.76). Decision 5: "by a model on one
    beetle's depth map, not photographed".
11. **Section 3.5, the dye.** Add: "one dye misses a vote that acts by a limit; use several strengths".
12. **Section 1, step 4, "at the engine's speed".** Add "so far shown for three small kernels on one card".

## 11. Not checked

The history probe's figures, signatures, the underlay and its decoders, prior art and patents, the lab's
count of confessed errors and waiting time, exact sums, the salt trials, any timing, the device's fold, the
CPU fold, and colour. Kept planes were tried for four green sites, as in the synthesis. Part I is another
reviewer's.

## 12. Commands

In `evidence/`; builds with `CARGO_INCREMENTAL=0 cargo build --release --locked --jobs 6` in `front-again/`.
`sh more.sh`, `sh floors.sh` and `sh stored.sh` make the pictures; peak memory 2.8 GB. Then
`where-off.py <folder> <rules> <crops>`, `sum-up.py`, `floor-harm.py <crop>=<g file>`, `stored.py`,
`close-where.py`, `impostors.py st:0 st:1 jav:0 jav:1`, `impostor-harm.py <png>`, `restoration.py`,
`alibi-null.py st0 st1 jav0 jav1`, `outline-other.py`, `dye-miss.py`. The head of each says what it reads
and what would fool it. The dumps and the pictures made from them are not in the repository.

## 13. After the revision

Read: the proposal at f223c0f69 whole, the root's ruling, the lane `impl/qf-hazefloor` at 5bc39f5e7 and the
haze rule's review, sections 8 to 10. No new probe. **Verdict: fit once the sentences below are changed.** The
twelve changes are in, and nothing in sections 2, 3, 9 and 10 now claims more than was measured, but for the
points listed. What still fails is in the new build order.

### The twelve changes

| | State |
| --- | --- |
| 1 to 7, 11, 12 | Made, with my figures and their limits |
| 8 | Made otherwise, by the ruling. No sentence "the first group changes no plate" is needed now |
| 9 | Made. **My own wording for rule 52 was too narrow**, see point 8 |
| 10 | Made: the control is there. The decision it belonged to has left the list, by the ruling |

Every figure marked E was compared with the tables here. All are copied right. Two are said without a limit
that they need (points 6 and 7), and one table row covers a stack that I did not run (point 3).

### What must still change

1. **Step 3 does not stand by itself.** Its Develop socket is "one text for processor and device, with account
   and hash". The type, the recorder and the printer that make this are built in step 8, and the account in
   step 11. Develop has no device path at all today (VERIFIED: no compute shader in `strehl-edit` or
   `strehl-ui`; the one shader in the desktop is the HDR view). And "no estimate has a basis" hides that step
   8's share of this work is called weeks.
2. **The test of steps 3 and 10b cannot stop a useless tool.** "Win on two of three", blind: a tool that does
   nothing wins by chance in 50 % of cases (DERIVED). Three of three lets 12.5 % through.
3. **Section 4, "on every stack at hand", is not true.** My 15 crops are of seven animals. The beetle with the
   false patches is not one of them. The substrate note has two rectangles of it, for the rule without a floor.
   I also ran the exact rule, and the product folds it in slots. The 97 % is for the rule without its floor.
4. **Step 2 does not say enough to reach a plate.** It is the right first case, and it is close. But the floor
   is reached only by an environment variable (VERIFIED: nothing in `strehl-ui` names it), so "switch it off"
   needs a control that nobody has listed. "A dark animal without the haze round its glints" also hides what its review says: at the worst
   place the patch falls from 322 to 101 DN, with 28 by default and 43 in the skin; the first jewel beetle's
   yellow patch is not cured; of eight blocks drawn by lot one shows the gain. "82 to 11" is one beetle, one
   rectangle.
5. **Step 1 contradicts itself.** The host refuses "whoever asks", and "a capture started by hand asks nothing
   new". The host cannot tell his hand from a script that leaves its name out, and section 7 says that an agent
   running as him can use what he can use. So its own stopping test must fail. "Small" has no basis.
6. **Section 3.1, "off at up to 1.1 % for these rules"** is from five crops. On the fifteen it is 2.8 %.
7. **Section 3.2, "seams 1.22 times"** is one rectangle. On the other three it is 1.03 to 1.08.
8. **Section 9, rule 52.** Fold and gather are not all that changes the kept planes. Decoding, the four-shot
   assembly, joined highlight frames, placement and noise come before them.
9. **Step 6's test is one fault and two agents.** Chance decides that. It also has to count the dump's device
   time on the side of the bench.
10. **Section 1, "most ideas are first tried from a file".** Not measured, and 3.1 says for which kind.
11. **Decision 1, "the RAWs can always make it again"**: only while they are kept.

### The replacement sentences

As handed back after f223c0f69. The number is the point above.

- **A** (1). Step 3, (b): "The Develop socket, first on the processor only, as plain Rust with a hash. The
  recording, the device and the account follow with steps 8 and 11." Its cost: "Weeks (ARGUED)."
- **B** (2). Steps 3 and 10b: "A tool that does not win on all three goes."
- **C** (3). Section 4, "Shown": "on crops of seven animals, by the exact rule and not the product's slots; the
  beetle with the false patches was not among them". After "97 % of the finished gains in detail": "(the rule
  without its floor)".
- **D** (4). Step 2, still to pass: "A control in the desktop, since none exists." He can: "See detail come back
  where glint light had covered dark skin. Most of the animal looks the same." It has passed: "(one beetle, one
  rectangle, before the restoration). The worst patch falls from 322 to 101 DN; the default has 28 and the skin
  43. The first jewel beetle's yellow patch is not cured."
- **E** (5). Step 1: "While a mandate runs, the host refuses anything outside it, whoever asks. Without a
  mandate it cannot tell his hand from a script that hides its name; the test covers a running mandate only."
  Delete "Small."
- **F** (6). Section 3.1: "up to 1.1 % on these five crops and 2.8 % on the review's fifteen (E)".
- **G** (7). Section 3.2: "whose seams are 1.22 times the steps elsewhere on one rectangle and 1.03 to 1.08 on
  three".
- **H** (8). Section 9, rule 52: "Kept planes stay valid while their inputs and the source hash of everything up
  to and including the fold (decoding, assembly, highlight joining, placement, noise, gather, fold) are the
  same."
- **I** (10). Section 1: "an idea of one kind, a rule that weighs today's evidence, is first tried from a file".
- **J** (11). Decision 1: "It can be made again while the RAWs are kept".
- **K** (9). Step 6: "three such faults; the device time of the dump counts for the bench; it must win on all
  three".

### The last pass, 449b10807

A, B, F, G, I, J and K carry the meaning. Four need a few words more:

- **C** left out that the 15 crops used the exact rule and not the product's slots.
- **D** left out "before the restoration". My own sentence had a fault: "322 to 101 DN" is the exact rule and
  stands beside "82 to 11", which is the slots. The eight blocks are the haze rule's review, without the floor,
  and not this one (E).
- **E**, in the root's joined wording, speaks of hard limits as if the host had them. Of the three it names, only
  the ends of the lens's travel were found in the host's code in a short search. The step has to build the
  rest, and its test has to try them.
- **H** left out the inputs. A hash of the source alone does not see a changed setting or alignment map.

One new sentence outside the list says more than its note: a turn of 12 degrees "took a third off the depth".
Nobody turned the beetle. It is computed from the survey, and step 5 says so.

### What the floor's lane has shown so far

It has: both folds bit-equal on made stacks and whole renders with the floor on five subjects (VERIFIED from its
ledger, its commits and its folder). It has not: a record, a review, a timing, a subject the number was not
chosen on, a look at native size. Its raw measures on finished masters exist for four subjects (`whole-*.json`;
the lane's, read here, not checked). Of the rule's fall in error on blocks where the default fails the floor
keeps 100, 100 and 103 % on the dragonfly and the two scarabs, and **64 % on the new beetle**, with 88 % of the
fall in light error and 404 blocks worse in light against 336. Most of those blocks are ones that the rule's
review calls loose, so the lane's own line on firm blocks must decide. It is the one figure to watch.

### Not checked in this pass

Sections 5 to 7 but for the control commands (the names in section 5 exist, VERIFIED) and the keys. The stake
table agrees with its script's output. Patents and prior art are the other review's.
