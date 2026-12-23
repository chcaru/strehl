# Review of the agent toolbox proposal (lane qf-agenttools)

**Date:** 2026-12-23. **Reviewed:** `docs/proposals/2026-12-agent-toolbox.md` on `impl/qf-agenttools`,
part one at 508982dad, both parts at 1886dab0d. **Branch:** `impl/qf-review-agenttools`. Nothing in the
product and nothing in the proposal was changed. Scripts, tables and crops are in
[qf-agenttools/](qf-agenttools/).

## Verdict

**Ready for the owner after the changes in section 9.** The direction is right and its two load-bearing
parts hold: the replay of a region is real on six stacks, and the map route, which the author had not
tried, works on one real case with equal bits on both folds. But the text promises things that are not
so: a patch that is not in today's picture, a hunt that "found every planted fault", a first phase of
"days", and a rule about opening stacks that nothing in the design enforces.

**Five lines for the owner**

1. **First you get** a way to point at a place and see, in seconds, which planes made it and what the
   sharpest plane shows, and to try a changed rule there.
2. **You will not get** repairs that think for themselves after a re-stack, nor a cure for colour rims,
   a knocked subject or a place no plane has sharp.
3. **It costs** nothing in speed when unused. Phase 1 as written is weeks, not days; it takes up to 20
   GB of cache, and every engine update means testing every saved change again.
4. **Not known:** whether a repaired region stays right through the restoration, whether the hunt can
   rank well enough to save looking, and whether a tool made for one animal ever helps a second.
5. **I recommend** yes to a smaller phase 1 (see, and try a rule), tools through a map after it, and no
   to sharing and Rattle for now.

## How it was tested

Own program, built from a copy of the author's scratch sources, on kept dumps of placed planes:
dragonfly (151 planes), jewel beetle (107), weevil (199), two scarabs (135 and 182), a close-up (64).
Sizes are in merge px unless said. **Times are rough:** one or a few runs, on a PC that other lanes
share.

The replay and seam measures were first shown an input that makes them fail. A render moved by 1 px
reads thousands of DN in the replay test. A square made 2 % lighter reads 0.9 to 1.4 % in the seam test
on the wing and 0.4 to 1.0 % on the dark body. The bit comparison of the two folds has its own check:
the map changed the picture, so a fold that had ignored it would have differed.

## 1. The map route (the load-bearing claim)

I built it in my scratch copy. The tool is plain Rust on the processor. It sees only one placed plane at
a time and writes a number from 0 to 1 for each place at the two finest levels. The fold multiplies the
plane's evidence by it ([patch-map.py](qf-agenttools/scripts/patch-map.py),
[map-door.txt](qf-agenttools/tables/map-door.txt), [map-read.txt](qf-agenttools/tables/map-read.txt)).

| Question | Answer (MEASURED, dragonfly, 1,408 square, 151 planes) |
| --- | --- |
| Device equals processor? | **Yes: 0 of 23,789,568 values differ,** with the map and without |
| Cost on the device | None seen: 9.4 ms a plane without, 9.3 to 9.4 with, a 10 MB upload a plane included |
| Cost on the processor | None seen: 47.8 ms a plane without, 46.3 with |
| The tool itself | 12 ms a plane, more than the fold of that region |
| Case 1, first disc | 1,526 DN today; 207 with the map; the sharp plane 56 has 246 |
| Case 1, second disc | 2,211 DN today; 311 with the map |
| Harm inside the region | Fine contrast lower by over 10 % in 16 % of blocks (9 % with a milder setting) |
| Outside, 32 px fade | 0.3 DN at 99 % and 48 at most within 16 px; nothing beyond |
| Outside, hard edge | 9.9 DN at 99 % and 12,092 at most within 16 px |

These folds use one sum and their own noise gate, so "today" is not quite the render's value (1,145 in
the author's box). With no map, nothing is recorded or sent, so the fold's work is unchanged (VERIFIED
in my patch). My patch reserved memory for the map always; a product must reserve it only when one is
present.

**Walked through the real cases:**

| Case | Is a map enough? |
| --- | --- |
| Discs (1) | **Yes**, as above. The harm is the same kind the author measured, so the eye still decides |
| Slipped plane (7) | **Nearly, to leave it out.** Plane 30 at nothing against never folded: over 1 DN at 0.04 % of places, 65 DN at most. To *shift* it: no |
| A run of planes left out (0 to 20) | **Not fully.** Over 1 DN at 2.9 % of places, 12,914 at most. Where those planes mattered, 12.9 % of places keep an error over 5 DN |
| Yellow patch (3) | **No.** See section 2: nine arms changed nothing at that place |
| Dark line (4) | **Not shown.** The loss is made larger by the restoration, after the fold. A map can lower other planes there; it cannot change the noise gate |
| Lost dark skin (2) | Possible, if the tool sees all planes first: two passes over the region (ARGUED) |

**Why a plane at nothing is not a plane left out** (VERIFIED in code): it still enters the plain mean,
the base and the clamp to the frames' range. The project already knows this. The header of
`merge_cmd/region-repair.rs` says a separate accumulator is essential for that very reason. **So "leave
a plane out" must be its own operation, folded without the plane, not a map of zeros.**

**Is a map free of seams? No, no more than a rule.** A map that fades to 1 is the author's "fade the
rule". The weights go as evidence to the eighth power, so a soft map still switches planes abruptly. In
six of ten fades of a rule the picture had made under a tenth of its change where the rule was at 0.7 to
0.8 of its strength ([late-switch.txt](qf-agenttools/tables/late-switch.txt), MEASURED). The seam moves
inwards; it does not vanish. The map and "fold twice" are therefore not two choices. **The map says what
changes; folding twice says how it joins.** Part two does not say this.

**What it forgets to count: disk.** The author's 0.8 GB for a region of 1,024 px at two levels is also
what a saved change weighs. Twenty such changes are 16 GB beside one photograph (DERIVED). One byte a
place would make that 4 GB. The proposal must set a limit.

## 2. Cases, and what the design does with them

**Case 3 is not a fault in today's picture.** The place reads 26 DN there in my measure (29 to 31 in the
lanes'), against plane 62's 31. The 83 DN belong to a trial of a haze rule that did not ship. Today's
value at that place sits exactly on the clamp (22.00 against a least captured 22.00). Leaving out planes
0 to 8 or 0 to 40 at four sets of levels, or 0 to 61 at two levels, moved it by 0.0 DN
([case-3.txt](qf-agenttools/tables/case-3.txt), MEASURED). So "83 falls to 30" is unproven, and phase
2's proof "cases 1 and 3 mended on his pictures" cannot be run as written.

**The clamp is missing from "why".** On six stacks 17 to 54 % of the fold's green values, and 30 to 72 %
of the dark ones, sit exactly on the least or greatest captured value
([clamp.txt](qf-agenttools/tables/clamp.txt), MEASURED). There a list of planes and weights does not
explain the number. "Why" must give the sum before the clamp, the clamp's two bounds, and which one
held.

**Case 1's safety is overstated.** "Held to the wing it cannot touch the weevil" is true. But the review
of that rule found real things on the wing cut by it. The region should be the discs, not the wing.

Cases from the records that the proposal does not use:

| Case | Through this design |
| --- | --- |
| Green speckle beside a fused stripe (Q49, Q59) | Partly. The cause is the clamp, so "why" as drafted would not show it. Keeping near planes cures it, and a window of planes brought another patch back |
| Coloured cluster on the dragonfly (Q50) | Yes: keep chosen planes in a small region, or heal |
| Colour rims from the lens (Q81, Q82) | **No operation.** The cause is a shift that varies over the field |
| Knocked subject (Q77) | **No.** Part of the stack needs another alignment map |
| Colour lent across sharp edges (Q14) | **No.** It needs neighbours, after the fold. A map cannot reach it, and a script's patch would be called "retouch" |
| Colour of the hairs (C12) | It is real. The right answer is "nothing to mend", and the tool should be able to say so |

**Operations of cases 5 to 8** (site list, gain, shift a plane) are in the table of changes and in no
phase.

**Where it gives less than he asked, is that shown?** Mostly argued. The antenna example is honest and
is labelled as argued.

## 3. Is the seeing real?

**Yes, with two conditions the proposal does not state.** Error of the replayed region against the
render, DN at 99 % ([edge.txt](qf-agenttools/tables/edge.txt), MEASURED):

| Distance from the region's edge | Dragonfly | Beetle, dark body | Weevil | Close-up |
| --- | --- | --- | --- | --- |
| 32 to 64 px | 101 | 1.0 | 3.4 | 78 |
| 128 to 192 px | 9.7 | 0.12 | 0.49 | 13 |
| 192 to 256 px | 1.3 | 0.03 | 0.14 | 5.1 |
| 256 to 320 px | 0.4 | 0.01 | 0.05 | 1.9 |

- **A region must start on a multiple of 128 merge px** (256 picture px). Started 2 px off, the *middle*
  is wrong by 21 DN at 99 %; 16 px off, by 67; 64 px off, by 14. The example calls (`center=...,
  size=768`) would break this.
- **"1,024 merge px is the smallest honest replay" is an artefact.** A guard drops the coarsest level
  under 8 px. With that level kept, a 512 region reads 1.4 DN at 192 px from its edge; with the guard,
  137. One constant makes the smallest useful region a quarter of the area, though only its middle 128
  px can be trusted to that figure.
- **The region's own noise gate is not equal to the render's.** It matches at 99 %, but single places
  are off by up to 81 DN. The render's gate must be kept.
- **"The noise plane follows from the light and is not stored" is false.** It is off the formula at 1.0
  to 3.0 % of places on three stacks, 17 % on the close-up and 21 % on the beetle, where whole planes
  were rebuilt. Case 4 is about exactly that noise. It must be cached.
- **What 1.4 s leaves out:** reading (about 2 to 3.5 s), starting the device (3 to 4 s a process),
  decoding and placing the planes (not timed by anyone), and everything after the fold.
- **Can the fold itself say why?** Partly, and it already does. `STREHL_PYRAMID_WEIGHT_DUMP` writes, for
  each level and place, the winning plane, its share, the number of planes that count, and the gate.
  Only the processor's fold has it. The proposal's table of what exists omits it.

**Would phase 1 have shortened two diagnoses?** From the commits and run ledgers (DERIVED):

- **The haze lane:** 71 minutes from start to cause. A bench would have saved the patched build, a
  failed run and waits: about 35 to 40. The next 100 minutes went on trying new rules.
- **The fine-winner lane:** about 30 minutes to the cause, on dumps already on disk. Little saved. Then
  about 90 minutes of trying remedies.

So the larger gain is in **trying a changed rule**, which the proposal puts in phase 2 while its summary
and phase 1's 2 s target promise it at once. It belongs in phase 1.

## 4. Seams: does phase 2 stand?

**It stands in one form: fold the region twice and fade the results.** Own measure: the step at the
region's outline beyond any step either picture has there, at 2, 8 and 32 px
([seam.txt](qf-agenttools/tables/seam.txt), MEASURED). Means, worst short arc in brackets.

| Rule and place | Hard edge | Rule faded over 64 | Results faded over 64 | Joined band by band |
| --- | --- | --- | --- | --- |
| Contrast floor, two levels, wing | 2.1 / 1.5 / 1.6 % | 0.2 / 0.4 / 1.0 % (5) | **0.1 / 0.3 / 0.7 % (4)** | 25 / 67 / 113 % |
| Contrast floor, all levels, wing | 1.4 / 1.5 / 3.0 % | 1.3 / 2.4 / 2.9 % (12) | **0.2 / 0.6 / 2.3 % (13)** | 66 / 136 / 188 % |
| The same, flat dark body | 3.8 / 2.6 / 3.5 % | 1.3 / 1.1 / 3.7 % (18) | **0.5 / 0.9 / 1.9 % (9)** | 0.2 / 0.6 / 2.1 % |
| Bad rule, flat dark body | 8.0 / 4.1 / 4.1 % | 1.5 / 2.2 / 5.6 % (22) | 0.4 / 0.9 / 4.5 % (16) | 11 / 31 / 39 % |
| Bad rule, wing | 77 / 69 / 52 % | 9 / 20 / 23 % (110) | 3 / 14 / 30 % (112) | 22 / 40 / 56 % |

- **Joining band by band,** which the proposal wants tested first in phase 2, is now tested. **It fails
  badly** beside bright parts: large glows and black holes. It should be struck.
- **By eye** (native crops, below) I see no edge from the contrast floor on the dark body or on the
  wing, even with a hard edge. On the dark body the bad rule shows plainly only when joined band by
  band.
- **The rule is sound only when the change is small along the region's edge.** No fade hides a large
  one: the bad rule on the wing still steps by 30 %. The program must measure the change on the outline
  and refuse a region that cuts through it. A fade of 128 px cannot be used beside a real edge.
- **The proposal understates the reach of a faded rule.** It quotes 7.8 DN at 65 to 128 px. Its own
  output has up to 457 DN within 16 px.
- **This way is already built, and the proposal does not say so.** `region-repair.rs` folds permitted
  planes in a separate accumulator and feathers the result in; the depth brush uses it.
- **It also shows the open problem.** With such a repair, the default restoration on pixel-shift stacks
  switches itself off for the *whole* picture, because the repair does not rewrite the two half sums.
  Phase 2 must repair the whole and both halves, or every repaired picture loses its restoration.

![Contrast floor on the beetle's flat dark body](qf-agenttools/crops/seam-dark-body.png)

Beetle, native 384 px tiles, one display transform; the region is the middle 256 px. Top: today, rule
everywhere, hard edge. Bottom: rule faded over 64, results faded over 64, joined band by band.

![A bad rule on the same place](qf-agenttools/crops/seam-dark-body-bad-rule.png)

The same with "prefer dark planes". The last tile shows the glow and the hole of the band join.

![Contrast floor on the dragonfly's wing](qf-agenttools/crops/seam-wing.png)

Dragonfly, 400 px tiles, contrast floor at all seven levels, same order.

## 5. An agent's own Rust

**Fair as a cost of use, not as a contest of languages** (VERIFIED in the author's sources).

- Same kernel source, same inputs, same thread counts. The WebAssembly time includes its copies. Good.
- The native build uses this processor's own instructions; the module uses 128-bit vectors. A build that
  runs on any PC would be slower than 0.2 ms. The text should say so.
- "The fastest form measured" holds for one thread. With eight, all are within 0.4 to 0.6 ms, except
  plain WebAssembly. The formula on the device is faster than all, by the author's own derived 0.08.
- "Under 1 ms measured, kernel included" is true only with hand-written vectors on eight threads.
- **Equal bits prove little here.** The kernel only adds, multiplies, divides and compares, and those
  are exact by standard. **Under the author's rules a kernel cannot take a square root:** without the
  standard library the compiler refuses `sqrt`, `ln`, `exp` and `powf`
  ([kernel-sqrt.rs](qf-agenttools/scripts/kernel-sqrt.rs), MEASURED). A real kernel needs a small math
  library from Strehl, the same on every form.
- **Python is missing from the comparison.** The author's own hunt was a Python script. Nothing shows a
  tool that a script was too slow for.

One kernel on one plane carries "Rust is quick to try and fast enough". It does not carry the ranking of
forms. **None of this matters much:** with a map, any language will do, as the author says. My map tool
took longer than the fold itself and still finished the stack in 2 s.

## 6. Plugins, and what the record says

The owner's condition is that nothing slows down. The map route meets it, so "yes, outside the fold" is
right. But the proposal says the decision record "refused" plugins, which is half of it. SYNTHESIS 3.4.1
also says **"the ruling is not 'cut the plugin system'"**, records the owner's earlier wish that
stacking techniques be "recomposable and easily contributable by others", and recommends shaders
composed at run time. The later ruling narrowed that to a focus field from the device.

| The record's reason | Now |
| --- | --- |
| A copy of 528 MB a frame | Stands for whole frames, not for a region |
| No access to the graphics card | Stands, and the map goes round it |
| A replacing kernel cannot be compared | Stands for kernels. A map can be switched off |
| Do not build it before it is needed | **Stands,** and is the reason for phases 4 and 5 to wait |

## 7. Safety, and "Rattle"

**By who wrote the code** is the right question, and the three answers are sound. Four holes:

1. **"Opening a stack never runs code" is stated, not enforced.** The list also has a field for a
   script, the tool's source is saved as evidence, and a later formula phase would store something that
   runs. The design needs a rule a test can check: the reader of change lists knows no operation that
   names a program, and the desktop does not link a module runtime or a library loader.
2. **A stranger's stack is read by an agent with a shell.** Its notes, reasons, journal and scripts are
   text that can tell that agent what to do. This is the likeliest attack, and section 17 does not name
   it. The bench must mark such text as foreign, and an agent must never run a script from it.
3. **"A stranger's source is built only in the contained process" cannot be done in the container as
   tried.** Its job object allows one process, and the compiler starts a linker (ARGUED from the code).
4. **"The network" was one connection to this PC.** Nothing outside was tried. Linux and macOS: nothing,
   as the author says.

**Rattle, checked by me.** Read: the [repository](https://github.com/anthropics/rattle), its [language
README](https://github.com/anthropics/rattle/blob/main/rattle/README.md),
[guide](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md) and [threat
model](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md), and the
[repository's record](https://api.github.com/repos/anthropics/rattle). Not run by me.

| Claim | Confirmed? |
| --- | --- |
| It exists, from Anthropic, Apache-2.0 | **Yes.** Created 17 December 2026; one commit, "Initial release", the same day |
| "Not maintained and not accepting contributions" | **Yes,** word for word |
| Linux only | **Yes:** "x86-64 Linux with no glibc" |
| Can prove a function does not panic, ends, and does no input or output | **Yes.** The guide defines `#[total]` so, "if no thread is starved" |
| Cannot bound memory, stack or time | **Yes.** "We make no claims about time, memory usage or side channels" |
| Not for untrusted code | **Yes:** not "for deployment or verification of untrusted or malicious code" |
| Four to six hours and 32 GB to build | **Yes,** for the compiler from source; 16 GB to use it |
| **Missing from the proposal** | Contracts are only to be relied on "from a verified program". A kernel is a library, so it is not covered alone. Doing no input or output is not said to mean "same input, same output" |

I found no announcement page by Anthropic, only the repository and press reports. "Not yet" is right.

## 8. Hunting, honesty, phases, costs

**The hunt.** The text is honest about ranking and not about finding. "All 12 planted ones" were planted
only where the detector is strongest: sharp, firm, lit places (54 % of the crop), at 2.5 times the
light, against a threshold of 1.6. My plants, 60 of each kind
([hunt.txt](qf-agenttools/tables/hunt.txt), MEASURED):

| Plant | Found | Median rank |
| --- | --- | --- |
| The author's kind | 60 | 70 |
| 1.5 times the light | **8** | 192 |
| 2.5 times, radius 2 px | **1** | 95 |
| 2.5 times, on places under 60 DN | **28** | 85 |
| 2.5 times, where no plane is firm | **1** | 282 |

A random place already lies in a candidate's box 12 % of the time. So "finding is easy, ranking is the
work" is wrong: finding is easy for one kind of fault in good places. The summary's "found every planted
fault" must go. It also needs placed planes of the whole picture, which no render keeps.

**Classes.** By the proposal's own words a case does not always fall in one:

- Replacing a hot site from its neighbours (5, 6) and a gain for a plane (8) are arithmetic, not another
  choice, yet are filed under selection.
- A guided colour filter from a script is restoration, and would be labelled retouch.
- Learned colour profiles exist in `strehl-edit`; "generative" as defined might refuse them.
- **The awkward one:** pixels taken from a second capture of the same animal. No class fits.
- A map is a good answer here: through the clamp it can only choose among captured light, so any map is
  selection, whoever wrote it (ARGUED). The proposal should say so.

**Twenty changes at 61 megapixels.** The list works if each row opens its place. Missing: an order by
size of the change, accept by group, and what happens where two regions overlap.

**Phase 1 is not days.** The author's own yardstick is 7 to 9 days for a brush with a region re-fold.
Phase 1 has the harder half of that and adds a bench, six tools at once, a hunt with hit rates, a 2 s
target, and proof on three stacks and both folds. By that yardstick it is weeks (ARGUED). What could
stretch it:

- **Filling a region.** Decoding, four-shot assembly, highlight joining and rebuilt groups live inside
  `merge_cmd.rs` (16,637 lines) and work on whole frames.
- **"Why" on the device.** The best planes per level and place are not kept by either fold.
- **Hit rates** need stacks judged by eye with every fault marked. None exists.

**Saved changes against this month's engine** (DERIVED): the site lift moved every merged value, so
every check would run again. The glint layer carries light outside the fold, so a saved "leave out"
would have missed it without a word. If the haze rule became the default, a saved floor could be
useless. About 24 candidates came in three weeks. Each would have re-tested every change on every stack
that is opened.

**Upkeep of sharing.** Tests and reviews are counted. Not counted: the module runtime's security
updates, a pinned compiler so that modules rebuild to equal bytes, reading what strangers send, and
answering them. **Triggers:** phase 4's is real. Phase 5's, "when a second person asks", is too weak:
asking is free. Better: when a second person has used an accepted tool on a stack of their own and wants
to give one back.

## 9. Changes asked for

**Must be made before the owner reads it**

1. Say in summary line 1 and section 18 which phase lets him change a rule. Put trying a rule in phase
   1.
2. Remove case 3 as a fault of today's picture, from the table, the twenty calls and phase 2's proof.
3. Replace "found every planted fault" and "finding is easy" with the table above.
4. Split phase 1: **1a** the kept file, region fill, why, sharp, crops, trying a rule or map on a
   region; **1b** the hunt, only after 1a is in use. Drop "days".
5. State that the map route was tried: equal bits, no cost seen, case 1 works on one stack.
6. State that a map joins by folding twice; strike the join band by band; add the check on the outline.
7. Make "leave planes out" its own operation, not a map of zeros.
8. Name `region-repair.rs` and the restoration that switches itself off; require the halves to be
   repaired.
9. Count the disk of saved maps and set a limit.
10. Make decision 10 a rule with a test, and add the danger of a stranger's text read by an agent.
11. Quote SYNTHESIS 3.4.1 fairly.

**Should be made**

12. Regions start on multiples of 128 merge px; keep the coarsest level in small ones; correct the
    examples.
13. Cache the noise plane and the render's gate. Strike "is not stored".
14. "Why" gives the sum before the clamp, the bounds and which held. List the existing weight dump.
15. Correct the reach of a faded rule (457 DN within 16 px).
16. Say in case 1 that the region is the discs, and that real things on the wing were cut.
17. Redefine the classes; place cases 5, 6 and 8; add a second capture, learned profiles, and maps.
18. Give cases 5 to 8 a phase, or say they are not planned. Name what no operation covers (section 2).
19. Kernels need a math library. Say which build the 0.2 ms is, and when WebAssembly is under 1 ms.
20. The contained process as tried cannot build. "Network" was this PC only.
21. Rattle: add that only whole programs are covered.
22. The JSON example has a check that sits on its limit (0.90 and 0.90).
23. "Hours of renders" and similar: use the measured 71 and 30 minutes.
24. Count the upkeep in section 8, and change phase 5's trigger.

**The decisions.** Thirteen is too many, and several are not his to weigh.

| Decision | Advice |
| --- | --- |
| 1 workbench, 2 agent only proposes, 3 retouching, 4 nothing generated, 6 disk | Keep. 1 without the hunt; 6 covers saved maps too |
| 8 plugins, 9 own Rust | Join: "Tools an agent writes, outside the merge?" yes |
| 10 code on opening | Keep, as a promise with a test |
| 5 metadata, 7 formulas, 11 repository, 12 invitations, 13 Rattle | Strike as questions; state as defaults |
| New | "Hunt next, once the workbench is in use?" yes |

## 10. What could not be checked

- **The map on a second stack.** The beetle's arms did not start: machine time ended. The map results
  are one dragonfly crop and one tool.
- **Any region through the restoration, the glint layer and colour.** Nobody has tried it.
- Decoding and placing the planes of one region: no time exists.
- The seam test used squares, not drawn shapes, and one outline each on two animals.
- The author's timings of Rust and WebAssembly and the container trial were read, not repeated.
- Python's speed on the same kernel. Anything on Linux or macOS.
- The formula of section 4 was repeated on the beetle and the dragonfly at seven levels: 0 of 12,582,912
  values differ in each of six runs ([formula-equality.txt](qf-agenttools/tables/formula-equality.txt)).

## 11. Second look: the revised proposal at bf82caa25

Desk work only, 2026-12-23. No build, render or replay. Section numbers are the revised document's.

**Still between it and the owner: five corrections of wording, listed under "The first page" (1 to 4)
and "The author's own points" (the hair).** No new measurement is needed.

**The 24 changes: all made.** None is made only in part.

| Change | Where |
| --- | --- |
| 1 trying a rule comes first, 4 phase 1 split, "days" dropped | First page, 12 |
| 2 yellow patch withdrawn, 16 discs and not the wing, 23 measured minutes | 1 |
| 3 what the hunt misses | First page, 3 |
| 5 map trial reported, 11 SYNTHESIS quoted fairly, 19 maths library and which build | 5 |
| 6 folding twice, band join struck, outline check; 7 leaving planes out; 8 both halves; 9 disk; 15 reach; 22 example | 4 |
| 10 rule with a test, foreign text; 20 container; 21 Rattle | 9 |
| 12 grid and coarsest level, 13 noise and gate kept, 14 the clamp in `why` | 2 (12 also 6) |
| 17 classes | 8 |
| 18 cases 5 to 8, and what nothing covers | 4, 1 |
| 24 upkeep, trigger of phase 5 | 10, 12 |

**The first page.** Sentences that are not true as they stand:

1. **"Then it tries a changed rule there and shows the result in seconds."** Only once the region is
   filled. The first look has never been timed (section 13). And what it shows is the merge's result,
   before restoration, glint layer and colour, not the finished picture. Both belong on this page.
2. **"Each time an agent first had to build a private copy of the program."** Not each time. The lane of
   case 1 found its cause on dumps already on disk. "Often" would be true.
3. **"You can make every one of them by hand too."** Not a map worked out by a tool. True of the rules,
   the planes left out and Develop's operations.
4. **"Nothing in speed when unused."** That is a pass line, not a result. No whole render has been
   timed, and each render will write one small file. "It must cost nothing" would be true.

Smaller: 1,526 DN is the replay's figure; the author's box in the picture has 1,145. Decision 2 costs
the owner an evening or more of marking faults by eye, which only section 12 says; the length is not
known.

**The eight decisions** can each be answered in a word. Eight is right. Two notes: in 5, "if no" should
say that heals stay in Develop as they are today; 7 asks two things at once, as I had advised, and the
second half matters only from phase 2.

**The author's own points:**

| Point | My view |
| --- | --- |
| 28 bytes, 4.4 and 8.8 GB | The sums are right. The short list for values that are not whole numbers is not counted; at up to 4 % of places it could add about a tenth (DERIVED) |
| One byte a place | Fine near 1. **Risky near 0:** where every plane's number is under 1/510, all become nothing and the place falls back to the plain mean. Even steps suit a map badly when its numbers are raised to the eighth power. Try steps in the logarithm (ARGUED) |
| 400 MB and 1 GB | Reasonable. 1 GB holds five changes of 151 planes, or two of 300. Say so |
| Phase sizes | Honest as ARGUED |
| Outline limit left open | Right to leave open, but **not as an average.** By that measure the floor on the wing changes the outline by 4 % and the bad rule on the dark body by 5 %, so no limit parts them there. The text quotes only the bad rule on the wing, 39 %. Use the worst short arc as well |
| Opening tests nothing | Agreed. An old render should show which engine made it |
| Off when light takes a new path | Right, but nothing says how the program would know. It needs a number that each engine change of that kind must raise |
| The hair as second example | A good choice. **Its figures are not labelled:** the text above says `#=` lines come from the author's probe. These come from the hair lane's record, which is not reviewed. Say so beside them |
| My seam table in place of the author's | Fine; it is copied correctly |

None of the points in this table but the hair's label stands in the way.
