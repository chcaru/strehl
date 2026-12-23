# A toolbox an agent can program: repairs made for one specimen, saved with its stack

**Status:** Investigation. Nothing in this document is built. Reviewed once; its changes are made. The
review is `experiments/quality-fixes-2026-12-18/reviews/qf-agenttools.md`.
**Date:** 2026-12-23.
**Ledger row:** `quality-fixes-qf-agenttools-2026-12-23`.
**The owner's idea:** "an agent could work with the toolbox of strehl and build custom tooling on the
fly, saved with the stack ofc, to fix certain issues and make certain improvements, do high precision
editing". Not tools through MCP, he thinks, but "much more detailed integration of some kind".
**His second note:** plugins are welcome "but only as long as it doesn't slow anything down". Finding
faults is "just as important" as changing them. Could an agent "write rust libs"? Could other people's
agents share tools? Can safety be proved, perhaps with Rattle?

Labels are the project's: MEASURED, VERIFIED (read in code or a source), DERIVED, ARGUED, UNVERIFIED.
**(R)** after a figure means the independent reviewer measured it, not the author.
**px** is a pixel of the finished picture. The merge works at half that size: 1 **merge px** is 2 px.
**DN** is the sensor's own number. A **plane** is one focus position. The **fold** is the merge.

## Summary for the owner

**Worth doing, in small steps, starting with seeing.** This month's hard faults were found by looking
inside the merge at one place. Often an agent first had to build a private copy of the program. That
should be part of Strehl.

**What you get first (phase 1a): a workbench.** An agent, or you from the command line, points at a
place. It says which planes made it and why, and shows the sharpest captured plane beside it. Then it
**tries a changed rule there**. Once the place is loaded, a try should take seconds; today it costs a
whole render, 57 to 91 s. The first look at a place has to load it, and that has never been timed. What
a try shows is **the merge's result**, before restoration, glint layer and colour, so not yet the
finished picture. In phase 1a it is only looked at, not saved.

**What comes after it, each only if the step before proved useful:**

- **A hunt** (1b): a ranked list of places to look at. The trial found bright, sharp-edged faults in
  good light. It missed nearly all faint and small ones, and half of those in the dark.
- **Repairs saved beside the photograph** (2), then **in Develop** (3) with before and after, a switch,
  and your yes or no. By hand you can set a rule's value in a region, leave planes out, and use
  everything Develop has. A map worked out by a tool you can only switch off, or hold to a smaller
  region.
- **Tools an agent writes,** in Rust or anything else. A tool never runs inside the merge. It hands the
  merge a **map**: how much each plane counts at each place. The reviewer tried this on the dragonfly's
  glint discs. In his replay the first disc fell from 1,526 to 207 DN; the sharp plane there has 246. No
  slowdown of the merge was seen. That is one stack and one tool.
- **Tools kept for the next animal** (4), and shared with others (5), much later.

**What you will not get:** a repair that thinks for itself after a re-stack; it is tested again and
switched off if it fails. Nor a cure for colour rims from the lens, a knocked subject, or a place no
plane has sharp.

**What it costs.** Unused, it must cost nothing in speed. That is a condition, not yet a result: no
whole render has been timed with it, and each render will write one small file. Weeks of work for phase
1a, not days. Up to 20 GB of cache, and up to 1 GB of saved maps a photograph. Every new version of the
engine means testing saved changes again when a stack is rendered again.

**What is not known.** Whether a repaired region stays right through the restoration that follows the
merge. Whether the hunt can rank well enough to save looking. Whether a tool made for one animal ever
helps a second.

**The main risk** is an agent that edits too much. The map that cleared the discs also lowered fine
contrast by over 10 % in 16 % of the blocks around them.

| Decision | My default | If yes | If no |
| --- | --- | --- | --- |
| 1. Build phase 1a, the workbench? | **yes** | Place, reason and a try in seconds | Each agent builds its own copy again |
| 2. Hunt next, once the workbench is in use? | **yes** | A list of places to check, with false ones. **You mark every fault on one stack by eye first** | Faults are found by eye, as now |
| 3. Tools an agent writes, Rust too, outside the merge? | **yes** | Odd faults can get their own tool | Only the rules Strehl has |
| 4. May an agent apply a change without you? | **no** | Changes appear in pictures unasked | It proposes, you accept |
| 5. Retouching in the list, labelled? | **yes** | Heals sit beside the other changes | Heals stay in Develop as they are today |
| 6. Anything generated? | **no** | Detail that was never captured | The program refuses it |
| 7. 20 GB of cache, 1 GB of maps a photograph? | **yes** | Second looks are fast. The maps matter only from phase 2 | Less disk, slower looks |
| 8. May opening a stack ever run code? | **no** | A stranger's stack could attack your PC | A promise, with a test |

**Settled unless you object:** an exported file names the classes of change used. No formulas run inside
the merge. Accepted tools live in this repository, ten at most. Nobody is invited to send tools yet.
Rattle is not used: it runs on Linux only and is not maintained.

## 1. The cases

From the records of this month's lanes, in `experiments/quality-fixes-2026-12-18/` and the
[quality hunt's log](2026-12-quality-hunt-log.md).

| # | Case | What had to be seen | Stage | The specimen's own change | How one knows |
| --- | --- | --- | --- | --- | --- |
| 1 | Out-of-focus glint discs, dragonfly wing | A disc has 1/14 of the skin's contrast and 18 times its light | Evidence | A contrast floor **on the discs** | Light against the sharp plane; real things around keep their contrast |
| 2 | Lost dark skin at depth steps, jewel beetle | Coarse levels take planes up to 75 away | Evidence, coarse levels | The relative rule, where it helps. Built since, off by default | Error against sharp planes: 0.203 to 0.103 |
| 4 | Dark line round bright flakes | A plane joined with highlight frames counts as 10 times noisier | Evidence | Another noise weight at the outline | Outline darker than the raws: 20.8 % today, 0.9 % in the raws |
| 5 | Hot sites: dashed lines, one dash a plane | One site bright in every plane | Frames | A site list. Built, off by default | Sites over 20 DN: 35 before |
| 6 | Particle specks | One site, one frame | Frames | Reject. Built, off by default | Planted specks found |
| 7 | A slipped plane | One plane's placement against its neighbours | Placement | Leave it out | Doubling gone; sharp plane agrees |
| 8 | A light step between planes | Each plane's light on still ground | Frames | A gain for one plane | The step gone, nothing else moved |
| 9 | Zipper between colour sites | The four site planes chose apart | Fold | None now: a general fix mended it | n/a |
| 10 | Glint squares | The split between glint and body layers | After the fold | Split or smoothing in a region | Squares counted: 43 on one stack |
| 11 | Fibre, crumbs, flakes on the animal | Is any plane clean there? | Planes, else develop | Take a clean plane; else heal | A sharp plane shows the skin, or it is retouch |
| 12 | Legs sink into black ground | Leg light against ground light, animal's outline | Develop | Local lift tied to the outline | Ground stays exact black |
| 13 | Ground key blackens 0.76 % of the animal | The key's mask over the outline | Develop | A "never black here" mask | Animal px at black: count |
| 14 | Faint patch on the ground | No plane is better there | Develop | A ground spot. Built | Below 0.02 nits |
| 15 | Veil beside a bright eye | Light spread 16 to 24 px: +79 to 108 % | Planes | A region fold from fewer planes | Light against the sharp plane |
| 16 | Dark animal, framing | The finished picture only | Develop | Region tone; the Plate tool | The owner's eye |
| 17 | Soft head front | Sharpness against plane number runs off the end | None | **Re-shoot** | No plane is sharp there |

Number 3 is withdrawn. It was a yellow patch on the beetle, and it belongs to a trial rule that never
shipped. Today's picture has 26 DN there and the sharp plane 31. Nine ways of leaving planes out or
keeping one moved it by 0.0 DN (R, MEASURED).

**On case 1 the region must be the discs, not the wing.** The general rule was refused because it cut
scales on the weevil. It also cut real things on the wing: a grainy patch kept 0.68 of its light and a
pale spark 0.74 (MEASURED by that rule's review).

What the table says (DERIVED from it):

- **Seeing is needed in all of them, and the merge's inside in ten.**
- **Most changes choose between captured planes.** Few need new arithmetic: 1, 2 and 4.
- **Several are masks, lists or ranges**, not kernels: 5, 7, 8, 11, 13, 14.
- **One has no repair.** The tool must be able to say "re-shoot".
- When a rule is right everywhere, as in 9, the engine should have it. The toolbox must not become the
  place where such faults hide.

**What no operation here covers:**

| Case in the log | Why not |
| --- | --- |
| Colour rims from the lens (Q81, Q82) | The shift varies over the field |
| Knocked subject (Q77) | Part of the stack needs another alignment map |
| Colour lent across sharp edges (Q14) | It happens after the fold and needs neighbours |
| Green speckle beside a bright stripe (Q49, Q59) | The clamp makes it. `why` will show it; keeping near planes cures it only in part |
| Coloured cluster in a glint (Q50) | Covered: keep chosen planes in a small region, or heal |
| Coloured hairs (C12) | It is real. The right answer is "nothing to mend", and the tool must be able to say so |

**What the hand work cost** (DERIVED from commits and run ledgers, R): the lane of case 2 took 71
minutes to find the cause. A workbench would have saved 35 to 40 of them. It then spent about 100
minutes trying new rules. The lane of case 1 took about 30 minutes to the cause and about 90 on
remedies. **So the larger gain is in trying a rule, and that is why it is in the first phase.** Dumps
took 7 to 64 GB a lane.

## 2. Seeing

### What a place must be able to say

1. **Why this value.** Level by level: the planes with the most weight, their light, noise and share.
2. **What the clamp did.** The fold holds every value between the least and the greatest that any plane
   captured there. On six stacks 17 to 54 % of green values sit exactly on one of those bounds, and 30
   to 72 % of the dark ones (R, MEASURED). There a list of weights does not explain the number. So `why`
   gives the sum before the clamp, both bounds, and which one held.
3. **What was captured:** the sharpest plane there, at the same crop and display transform. That is
   itself a selector and can be wrong. The report shows its neighbours too, and says "not firm" when two
   far planes score alike.
4. **What was done after the fold:** restoration, glint layer, colour, ground key.
5. **Is it trustworthy:** noise from the one injected model, and how well the plane is placed.

### What exists today

| Tool | Gives | Lacks |
| --- | --- | --- |
| `STREHL_PYRAMID_WEIGHT_DUMP` | For each level and place: the winning plane, its share, how many planes count, the gate | Processor's fold only; whole picture; nothing on the clamp |
| Region repair, `merge_cmd/region-repair.rs` | A region folded again from chosen planes, blended into the picture. The depth brush uses it | **Switches the default restoration off for the whole picture** on pixel-shift stacks (section 4) |
| Desktop control, `strehl-control.py` | State, previews, commands with a revision check | Nothing from inside the fold |
| Region popover, depth rail | Planes near a place | Weights, levels, reasons |
| Lanes' patched builds and replay scripts | Everything | Thrown away each time |

### Measured: one region today, and in a replay

Dragonfly, 151 four-shot planes, RTX 5090, 32 threads. **All times are rough: other lanes were at
work.**

| Step | Time | Note |
| --- | --- | --- |
| Whole render, nothing cached | 90.8 s | alignment 17, colour preview pass 13, fold 48, the rest 13 |
| Whole render, alignment cached | 56.6 s | still the whole picture |
| Region of 512 merge px, folded on the device | 0.18 s | 1.3 s on the processor; 0 of 3,145,728 values differ |
| Region of 1,024 merge px, start and fold | about 1.4 s | without reading, without the stages after the fold |
| Reading that region's placed planes | 2 to 3.5 s (R) | once a session |
| Starting the device | 3 to 4 s (R) | once a session |
| The picture's rows for a region, from the RAW archives | 5.0 and 5.7 s | 952 files, 2,560 of 6,400 rows, 8 threads |
| Placing those planes | **not timed** | the first look at a place pays it |

**How close a replay is to the render.** Error at 99 % of values, in DN, by distance from the region's
edge (R, MEASURED):

| Merge px from the edge | Dragonfly | Beetle, dark body | Weevil | Close-up |
| --- | --- | --- | --- | --- |
| 32 to 64 | 101 | 1.0 | 3.4 | 78 |
| 128 to 192 | 9.7 | 0.12 | 0.49 | 13 |
| 192 to 256 | 1.3 | 0.03 | 0.14 | 5.1 |
| 256 to 320 | 0.4 | 0.01 | 0.05 | 1.9 |

Four rules follow:

- **A region starts on a multiple of 128 merge px,** 256 px of picture. Started 2 merge px off, its
  *middle* is wrong by 21 DN at 99 %; 16 off, by 67; 64 off, by 14. The program moves the corner itself.
- **Only the middle is read.** At 1,024 that is the inner 384 to 512 merge px.
- **The render's noise gate is kept and used.** The region's own matches at 99 %, but single places were
  off by up to 81 DN.
- **The coarsest level is kept.** Today a guard drops it when a side is under 1,024. With it kept, a
  region of 512 reads 1.4 DN at 192 px from its edge; with the guard, 137. One constant would allow a
  region a quarter of the size, with a usable middle of 128 merge px.

**The difference of two replays is better still.** With and without the change, the border error nearly
cancels: 0.14 DN at 99 %, on a change of 2,033 DN at 99 % (MEASURED).

### Where the region's data comes from

Strehl keeps the sensor's numbers and never writes aligned planes. That stays. The workbench fills **one
region** and keeps that.

- **Size** (DERIVED): 97 % of placed values were whole numbers, so 16 bits hold them, with a short list
  for the rest. **The noise plane is kept too.** It differs from its formula at 1 to 3 % of places on
  three stacks, 17 % on the close-up and 21 % on the beetle (R, MEASURED). That makes 28 bytes a merge
  px and plane: 4.4 GB for 151 planes at 1,024, 8.8 GB for 300, a quarter of that at 512.
- **Lifetime:** made on demand, in the program's cache folder, never in the capture folder. Cap 20 GB,
  oldest first. Losing it costs one refill.
- **Key** (rule 52): the running program's hash, each archive's hash, the alignment map's hash, the
  settings that act before the fold, and the region. An installed update empties it.
- **What each render must keep:** its alignment map, colour correction, noise floors, gate, restoration
  fits and tone. A few megabytes (DERIVED), in one file beside the photograph. Without it the first look
  must measure again, about 30 s here.
- **The hard part is the filling** (VERIFIED). Decoding, four-shot assembly, highlight joining and
  rebuilt groups live inside `merge_cmd.rs`, 16,637 lines, and work on whole frames.

### The tools

"D" is DERIVED, "?" is unknown. Cost is for one place or region once its cache is filled. Every tool
returns numbers as well as crops, and every array behind them can be opened.

| Tool | It answers | Cost | Phase |
| --- | --- | --- | --- |
| `why` | Which planes made this, level by level, and did the clamp decide | 1.5 s D | 1a |
| `sharp`, `curve`, `reach` | What the best plane shows; contrast against plane number; is any plane sharp here | 1 s D | 1a |
| `crops`, `diff` | Any set side by side; what differs between two tries, and where most | 1 s D | 1a |
| `trial` | What a changed rule, a map, or fewer planes would give here | 2 to 4 s D | 1a |
| `plant`, `placebo` | Would my measure see a made fault; does the change "help" where nothing is wrong | as the measure; one fill each | 1a |
| `journal` | What was tried here before, by whom | none | 1a |
| `noise`, `levels`, `sites` | Is this above the noise; which size of detail; do the colour sites agree | 1.5 s D | 1b |
| `ablate` | Which rule makes it: each one off in turn | 1.5 s a rule D | 1b |
| `placement`, `light-steps`, `follow-site` | Is a plane out of place; does the light jump; is one sensor site hot | ? | 1b |
| `hunt` | Where to look next | section 3 | 1b |
| `seam` | Does the region's edge show | 1 s D | 2 |
| `stages`, `ground`, `masks` | The place after each later stage; what stands above black; does the key cross the animal | ? | 2 |

The engine's own parts must be callable: noise model, levels, reduce and expand. A lane that copies them
in Python has to prove its copy first.

**Aim for a try: 2 s from an edited rule to a new crop, never over 5.** The reviewer's trial on 1,408
merge px took about 1.4 s for one fold and 1.8 s for the tool (DERIVED from its times a plane); at 1,024
about half. The device stays started between tries. A region's result is an experiment, not a verdict:
only a full render decides.

### Measures that have earned their place

Each must find a planted fault before it may judge a repair (the project's rule).

| Measure | Its planted fault | How it can be fooled |
| --- | --- | --- |
| Light against the sharp plane | A disc added; 1 % light added | A wrong reference plane |
| Error against the sharp plane | A plane swapped, a blur | Noise counts as error |
| Fine contrast kept | A 10 % blur on known parts | Noise and disc rims count as contrast |
| Ground | A faint shape of known light | A real hair |
| Seam (section 4) | A lighter square; a hard-edged rule | A change that is an edge anyway |

## 3. Hunting

**One pass over the placed planes; several detectors share it; one ranked list.** Each entry carries its
place, size, evidence, how firm the reference is, and a guess at the case. A hunt proposes places to
look at. It never changes anything. No render keeps the placed planes of the whole picture, so the pass
has to run while they are made; its cost there is unknown.

**A small trial** (MEASURED, one detector, a Python script, a dragonfly crop of 2,816 px a side): 15 s
for 151 planes. It gave 369 candidates. Two known discs were among them, at places 31 and 48. Of the
first six crops looked at, four were false: the "sharp" plane was wrong.

**What it finds and what it misses** (R, MEASURED, 60 planted faults of each kind). A random place lies
in some candidate's box 12 % of the time, so a few finds mean nothing.

| Planted fault | Found of 60 | Middle rank |
| --- | --- | --- |
| 2.5 times the light, 9 px radius, in sharp, lit places (54 % of the crop) | 60 | 70 |
| The same, 1.5 times the light | **8** | 192 |
| The same, 2 px radius | **1** | 95 |
| The same as the first, on places under 60 DN | **28** | 85 |
| The same as the first, where no plane is firm | **1** | 282 |

**So one kind of fault, in good places, is found. The rest is not, and the ranking is poor.** A hunt
must publish this table for each detector, on stacks already judged by eye with every fault marked. None
exists yet; making one is part of phase 1b.

## 4. Changing

### The change list

A file of its own beside the photograph's edits (rule 56). Unknown fields are kept and written back. One
entry, to show the form (the numbers of its last two checks are invented):

```json
{ "id": "wing-discs-1", "name": "Glint discs behind the left wing", "class": "selection", "on": false,
  "stage": "evidence", "operation": "contrast-floor", "values": { "floor": 0.03, "levels": [0, 1] },
  "region": { "shape": "polygon", "points": [["..."]], "feather_px": 64 },
  "anchor": { "planes": ["<file names>"], "size": [9504, 6336], "patch": "wing-discs-1.png" },
  "why": "Plane 9 and its neighbours outweigh the sharp plane 56",
  "checks": [ { "measure": "light-vs-sharp", "before": 5.3, "after": 1.8, "at_most": 2.0 },
              { "measure": "fine-contrast-kept", "after": 0.94, "at_least": 0.90 },
              { "measure": "change-on-outline-worst-arc", "after": 0.04, "at_most": 0.10 } ],
  "made": { "by": "agent", "accepted": null, "program": "sha256..." } }
```

| Stage | Operations | Phase | After a re-stack |
| --- | --- | --- | --- |
| Planes | **Leave planes out**; keep or take some, in a region | 2 | By file name |
| Evidence | A named rule with its values; a map | 2 | Tested again |
| Develop | Region tone, key mask, heal, spot, patch | 3; most exists in `strehl-edit` | By position, checked with a small picture |
| After the fold | Restoration strength, glint split, colour smoothing | Not planned: a region through these stages is untried | n/a |
| Frames, placement | Site list and speck rejection (5, 6) | Not planned here: built already as switches for a whole stack | n/a |
| Frames, placement | Gain for a plane (8); shift a plane (7) | Not planned: no case left that needs them | n/a |

The list extends `strehl-edit`'s model of regions. It should not become a second one.

**When something changes:**

| Event | What happens |
| --- | --- |
| The photograph is only opened | Nothing. The rendered picture stands |
| Rendered again, new program | Checks run again. Pass: "re-tested". Fail: off, listed, reason given |
| The engine carries light by a new path | Off until looked at. **How it knows:** the engine has a number that each such change must raise, and each entry stores the number it was made under. A glint layer added this month would have slipped past a "leave out" |
| The fault is gone without the change | Offered for removal |
| Planes retaken | Names matched. One missing: that change is off |
| Frame moved or scaled | The small picture is found again; not found: off |
| Values fitted from this stack | Never fitted again silently |

The program must **never drop a change without saying so, and never keep one that fails its checks**. A
render with changes names them in its record and leaves nothing in shared caches.

**This has a price** (DERIVED, R). About 24 candidate engines came in three weeks. One change among them
moved every merged value. Tested at each opening, every stack would have paid each time. Hence the first
row.

### Leaving planes out is its own operation

A plane whose weight is nothing is **not** a plane left out. It still enters the plain mean, the base
and the clamp (VERIFIED; the header of `region-repair.rs` says so). Planes 0 to 20 at nothing, against
never folded: over 1 DN apart at 2.9 % of places, and 12,914 DN at most (R, MEASURED). So these planes
are kept from the region's fold altogether.

### How a change joins the picture

**A map or a rule says what changes. Folding twice says how it joins.** The region is folded with and
without the change. The difference is added with a soft mask, before the restoration. The mask lies
wholly inside the region, so the fold's result outside it stays bit-identical by construction.

The other way, fading the rule or map itself, is not enough. Weights go as the evidence to the eighth
power, so a soft rule still switches planes abruptly. In six of ten fades the picture had made under a
tenth of its change where the rule was at 0.7 to 0.8 of its strength. A faded rule also reached outside
its region: up to 457 DN within 16 merge px.

The step at the region's outline beyond any step either picture has there, at 2 / 8 / 32 merge px, worst
short arc in brackets (R, MEASURED):

| Rule and place | Hard edge | Rule faded over 64 | **Results faded over 64** |
| --- | --- | --- | --- |
| Contrast floor, two levels, wing | 2.1 / 1.5 / 1.6 % | 0.2 / 0.4 / 1.0 % (5) | **0.1 / 0.3 / 0.7 % (4)** |
| Contrast floor, all levels, wing | 1.4 / 1.5 / 3.0 % | 1.3 / 2.4 / 2.9 % (12) | **0.2 / 0.6 / 2.3 % (13)** |
| The same, flat dark body | 3.8 / 2.6 / 3.5 % | 1.3 / 1.1 / 3.7 % (18) | **0.5 / 0.9 / 1.9 % (9)** |
| Bad rule, flat dark body | 8.0 / 4.1 / 4.1 % | 1.5 / 2.2 / 5.6 % (22) | 0.4 / 0.9 / 4.5 % (16) |
| Bad rule, wing | 77 / 69 / 52 % | 9 / 20 / 23 % (110) | 3 / 14 / 30 % (112) |

- By eye the contrast floor left no edge on either animal.
- **No fade hides a large change.** So the program measures the change along the outline and **refuses a
  region that cuts through one**. **An average along the outline is not enough:** by it the floor on the
  wing reads 4 % and the bad rule on the dark body 5 % (R), so no limit parts them. The worst short arc
  counts as well. Both limits are fixed before phase 2's first run.
- Joining the two results level by level was tried too. It leaves glows and black holes beside bright
  parts, and is out.

**The restoration is the open problem.** Region repair works this way today, but it repairs only the
whole stack's sum. The restoration also needs the sums of the two half stacks. They no longer match, so
the default restoration switches itself off for the whole picture (VERIFIED). **Phase 2 must repair the
whole and both halves.** Nobody has yet taken a repaired region through the restoration.

### What it costs a render

| | Device | Processor |
| --- | --- | --- |
| No change in the list | must be nothing: no step is added. Not yet timed on a whole render | the same |
| A map on 1,408 merge px, two levels | none seen: 9.3 to 9.4 ms a plane, 9.4 without (R) | none seen: 46.3 ms, 47.8 without (R) |
| Making that map | n/a | 12 ms a plane (R) |
| Folding a region of 1,024 twice | 14 % more folding, about 1.5 s for 151 planes (DERIVED) | about 10 s (DERIVED) |
| Memory for that | 350 MB a sum; up to 1.4 GB with both arms and both halves (DERIVED) | the same |

**Saved maps cost disk.** At full precision, two levels of a 1,024 region weigh 5 MB a plane, 0.8 GB for
151. Twenty such changes are 16 GB beside one photograph (DERIVED). So:

- **One byte a place,** in the try as in the saved change, so that what was judged is what is kept. That
  is 0.2 GB for 151 planes. Even steps are fine near 1 and risky near 0: where every plane's number
  rounds to nothing, the place falls back to the plain mean. Steps in the logarithm are the thing to try
  (ARGUED). Whether 256 are enough is UNVERIFIED.
- Planes the map leaves alone are not stored. One map for all planes, or one number a plane, is offered
  first.
- **Limits: 400 MB a change, 1 GB a photograph.** That holds five maps of 151 planes, or two of 300.
  Over that, the change is refused with its size named.

## 5. Tools an agent writes

### The map: tried by the reviewer

A tool never runs inside the fold. It sees placed planes, and writes a number from 0 to 1 for each place
and level. The fold multiplies the plane's evidence by it. The language no longer matters: both folds
read the same numbers.

The reviewer built this in scratch: plain Rust, one plane at a time, dragonfly, 1,408 merge px square,
151 planes (all R, MEASURED):

| Question | Answer |
| --- | --- |
| Do device and processor agree? | **Yes: 0 of 23,789,568 values differ,** with the map and without |
| Is it slower? | No added time per plane seen, in one rough run |
| First disc | 1,526 DN today, **207** with the map, 246 in the sharp plane |
| Second disc | 2,211 DN today, 311 with the map |
| Harm | Fine contrast lower by over 10 % in 16 % of blocks; 9 % with a milder setting |

**What it does not show:** a second stack, a second tool, the stages after the fold, or whether 16 % is
disc rims or real veins. "Today" is not quite the render's value, since these folds used one sum and
their own gate. The author's own replay gave the first disc 1,145 DN, and 388 with the same floor.

**What a map cannot do:** shift a plane, change the noise gate, leave a plane out, or act after the
fold. Case 4 is therefore not shown. Case 2 would need a tool that sees all planes first (ARGUED).

### "As long as it doesn't slow anything down", made measurable

1. **No tool in use:** same bytes out, no folder searched, no file read, no memory taken.
2. **A tool in use:** added time is at most the tool's own work plus the region's extra folds.
3. **The fold's path:** the tool never runs on the thread that feeds the device.
4. **The result:** device and processor give equal bits with the map.
5. **A slow tool** is stopped by a count of steps, never by a clock, so the result does not depend on
   the PC's load. Native code has no such count: it is ended from outside and its map is not used.

### "Letting an agent write Rust libs": measured

One kernel, the contrast floor, on the light of one plane, 1,048,576 places. **Rough times.** Same
source in Rust and WebAssembly.

| | Formula | Native Rust library | WebAssembly |
| --- | --- | --- | --- |
| Floor, ms a megaplace, 1 thread | 1.1 to 1.6 | **0.19 to 0.21**, built for this processor | 4.0 to 5.1; 1.3 to 1.4 with hand-written vectors |
| The same, 8 threads | 0.5 to 0.6 | 0.4 | 1.0; vectors 0.5 to 0.6 |
| 7 by 7 pooling, 1 thread | cannot | 28 | 57; with a step count 73 |
| Wait per try | under 10 ms; 3 s on the device | **0.2 s** | **0.2 s** |
| A wrong index | cannot happen | **ends the program that loaded it** | stopped, host goes on |
| A loop that never ends | cannot happen | **hangs** | stopped by the step count |

- **It helps, mostly because it is quick to try:** 0.2 s, against about 41 s for a small test program
  built with Strehl. With eight threads the forms hardly differ.
- **A build that runs on any PC would be slower** than these 0.2 ms.
- **Kernels need a maths library.** Under these rules (no standard library) the compiler refuses square
  roots, logarithms and powers (R, MEASURED). Strehl must supply them, one version for every form, or
  equal bits are lost. This kernel only adds, multiplies, divides and compares, so its equal bits prove
  little.
- **Python was not compared.** The hunt above was a Python script and was fast enough. Nothing here
  shows a tool that a script was too slow for. One kernel on one plane does not rank the forms.

**My choice:** any language in the workbench, in a separate worker process, 5 µs a call. WebAssembly,
from the same Rust source, only when a tool is kept for reuse.

**Formulas inside the fold's shader** were tried too. A small checker refused all nine bad formulas and
passed both good ones; device and processor gave equal bits, repeated by the reviewer on two stacks at
seven levels. But a formula sees one place in one plane, and a stored one is code. The map does its
work, so it is not planned.

### What the decision record says about plugins

[SYNTHESIS](../research/SYNTHESIS.md) chose one program with nothing loaded while it runs, and no
WebAssembly. It did not refuse the idea. Section 3.4.1 says **"The ruling is not 'cut the plugin
system'"**. It records the owner's earlier wish that techniques be "recomposable and easily
contributable by others", and says a design must be judged on the contributor's experience alone. It
also keeps shaders composed while running, for the project's own kernels.

| Its reason | Now |
| --- | --- |
| WebAssembly copies what it works on, 528 MB a frame | Holds for whole frames. For one plane of a region it is 16 MB in and out: under 1 ms only with vectors and eight threads |
| It cannot use the graphics card | Holds. The map goes round it |
| Swapped kernels make comparison impossible | Holds for kernels. A map can be switched off and compared |
| Do not build it before it is needed | **Holds.** It is why kept and shared tools wait |

### "Custom tooling on the fly" then means

- **A recipe:** a named list of steps. How to find the fault, which operation, which values to try,
  which checks must pass. It carries **the method, never the fitted value**, because the project forbids
  carrying a fitted correction to another scene.
- **A script or Rust tool with its result saved as data:** a mask, a list of planes, a map, a patch.
  Strehl checks and saves that. It never runs the tool again by itself.

**What he would not get.** Take an antenna that sways between planes. A script can follow the tip and
solve for a smooth bend. Strehl could apply it only if it had a "bend this plane here" operation, which
it lacks. Even then the answer is frozen: after a retake an agent must run the script again. That
example is argued, not one of this month's faults.

## 6. The interface for an agent

| Source | What it shows |
| --- | --- |
| [Zerene Stacker](https://zerenesystems.com/cms/stacker/docs/tips_for_retouching), [Helicon Focus](https://www.heliconsoft.com/focus/help9/english/HeliconFocus.pdf) | Retouch by painting from a source frame or another output. Helicon shows which source made a place, and keeps the history. No rule is changed, no reason given |
| [Nuke BlinkScript](https://learn.foundry.com/nuke/9.0/content/comp_environment/blinkscript/cpu_gpu.html) | One kernel text for both processors. Equal output is promised on some cards only. It has to be built, as Strehl's is |
| [OpenFX](https://openfx.readthedocs.io/en/main/Reference/ofxProcessingArch.html) | The host asks an effect which input area it needs. Each operation here must state its reach |
| [Lightroom's process versions](https://helpx.adobe.com/lv/lightroom-classic/desktop/process-and-develop-photos/develop-module-options.html) | Old edits keep their old engine until asked. Strehl does not keep old engines, so it must test again |
| [Code execution with MCP](https://www.anthropic.com/engineering/code-execution-with-mcp) | Tools offered as a code library: 150,000 tokens fell to 2,000 in its example. Running agents' code needs a sandbox |
| [CodeAct](https://arxiv.org/abs/2402.01030), [a 2026 test on 14 models](https://arxiv.org/abs/2608.06370) | Code against single calls: up to 30 % fewer steps in the first; equal or better on 11 of 14 models in the second |
| [Voyager](https://arxiv.org/abs/2305.16291) | An agent that keeps working code as named skills gets further. That is the case for recipes |

The owner's guess fits this. An agent on a fault asks hundreds of small questions and loops over planes.
That is a program, not a series of tool calls. **The proposal:**

- **`strehl bench`**, a mode of the existing program, holds one stack open and answers JSON lines. It
  keeps the device ready and the region cache open. By hand: `strehl bench why <run> --at 6772,1247`.
- **`strehl_bench.py`**, one file, wraps it. Pixels come as plain array files opened in place. A crash
  in either does not take the other.
- **The desktop** reads and writes the same change list. MCP stays possible and is not the main road.
- **No sandbox is claimed.** The agent's code runs with the rights the agent already has.

| Need | Rule |
| --- | --- |
| Addresses | Finished-picture px before crop or turn; planes by file name, number as help |
| Numbers | A name, a unit and a label. DN before tone, nits after |
| Crops | One display transform for a set; origin, size and light factor in the file and its name |
| Regions | The program sets the corner on the 128 grid and says how far the place is from the edge |
| Budget | `cost()` first; a limit given at the start; the bench stops itself and says what is left |
| Shared PC | Takes the project's lock when told where it is; holds nothing while idle |
| Resuming | Every try is written to a journal; a new agent reads it and goes on |
| Text from elsewhere | Marked foreign, and never obeyed (section 9) |
| Playbook | One page: look, name the cause, try the smallest change, run placebo and checks, propose |

### Two cases as they would be typed

Case 1, the disc at (6772, 1247). Lines marked `#=` are values measured with the author's probe. The
names are a draft. Calls 13 and 14 belong to phase 2.

```python
from strehl_bench import Bench
b = Bench.open("runs/dragonfly", cache="E:/bench", budget={"disk_gb": 5, "minutes": 20})        # 1
b.state()                 # program, planes, what the render kept, free memory, lock             # 2
r = b.region(at=(6772, 1247), size=2048)  # corner set to (5632, 256): 908 px or more to the edge # 3
r.cost()                  #= decode 5 to 6 s; 4.4 GB. Placing: not known                         # 4
r.fill()                                                                                         # 5
p = r.place(6772, 1247)
p.why(levels=[0, 1])      # planes, light, noise, share; sum before the clamp; which bound held  # 6
p.sharp()                 #= plane 56: 217 DN. Plane 9, the disc: 4,555. Picture: 1,145          # 7
r.crops(["picture", "plane:56", "plane:9"], light=1.0, out="look/")                              # 8
t = r.trial("contrast-floor", floor=[0.01, 0.03, 0.1], levels=[0, 1])                            # 9
t.table()                 #= disc 1,112 / 388 / 210 DN                                           # 10
t.kept("fine-contrast", outside="disc")   #= lower by over 10 % at 9 / 10 / 17 % of places       # 11
t[0.03].placebo(at=b.places_like(p, n=5))                                                        # 12
t[0.03].outline("discs.json", feather_px=64)          # refuses an outline through a large change # 13
t[0.03].propose("Glint discs behind the left wing", why=p.why())     # off until accepted         # 14
```

Whether the contrast lost in call 11 is disc rims or real veins is **not settled** by that figure. The
agent has to look at the crops before it proposes anything.

The second case is coloured points on a hair (C12), and it ends without a change. Its
figures are **not** the author's probe's. They come from the hair lane's record,
`experiments/quality-fixes-2026-12-18/qf-hairspeckle.md`, which is **not reviewed**.

```python
r = b.region(at=hair, size=2048); r.fill(); p = r.place(*hair)                                   # 15
p.why()                   # is the colour in the planes with the weight, or made after them      # 16
p.sharp(neighbours=2)     #= colour of single planes agrees (hair lane, not reviewed): 0.88 to 0.94 # 17
p.compare("runs/other-capture")   #= the same record: 0.71 to 0.78; about 0 for a wrong place    # 18
r.crops(["picture", "sharp"], light=1.0, out="look/")                                            # 19
b.journal.close("Colour of the hair is real. Nothing to mend.")                                  # 20
```

## 7. The owner's part

- **A list on the photograph,** in Develop, ruled like the rest: one row a change, with its name, class,
  region and a switch. One switch turns all of them off.
- **A row opens its place,** at native scale, same light. Hold a key to see before.
- **Accept or reject** each, or a group of the same kind. The list sorts by how much light each change
  moves, so that with twenty of them the large ones come first.
- **Overlaps:** two regions that touch are folded as one, in the list's order, and checked together.
- **By hand:** he draws a region, picks an operation from a short menu, turns one value, and sees the
  region redraw. An agent's row opens in the same controls. **A map from a tool cannot be made or edited
  by hand,** only switched off or held to a smaller region.
- **Smoothness:** the replay runs beside the view, never in its drawing thread. About 1.5 s is right for
  a try and too slow for a slider. If it does not come under 1 s, the control is a row of tried values.

## 8. Honesty

| Class | Meaning | Examples | Default |
| --- | --- | --- | --- |
| **Selection** | The value stays within what the planes captured at that place | Rules, maps, planes kept or left out (1, 2, 4, 7, 11, 15) | Allowed |
| **Correction** | Arithmetic on captured light by a stated model | Hot site or speck replaced from its neighbours (5, 6), gain for a plane (8), restoration, colour smoothing, learned colour profiles | Allowed |
| **Retouch** | Pixels from elsewhere in the picture, set by hand, or handed in by a script | Fibre healed, ground spot, any patch | Allowed, labelled |
| **Second capture** | Pixels from another capture of the same animal | None | Not planned. It would need its own label |
| **Generative** | **Detail** drawn by a model trained on other pictures | None | **Refused by the program** |

- **The program sets the class from the operation.** An agent cannot choose it.
- **Any map is selection, whoever wrote it.** Through the clamp it can only choose among captured light
  (ARGUED).
- A learned colour profile, as `strehl-edit` has, moves colours and draws no detail. So it is
  correction.
- A guided colour filter handed in by a script counts as retouch, because Strehl cannot check what it
  did. Built into Strehl, the same filter would be correction.
- **Selection can mislead too.** Leaving out planes can remove a real hair. So each entry says what the
  planes show there.
- **Tone** is develop, as today, and is not counted.
- **Export:** one plain line, such as "Selection: 3, retouch: 1 (0.02 % of the picture)". The [IPTC list
  of source types](https://cv.iptc.org/newscodes/digitalsourcetype/) has fitting terms.

## 9. Safety, by who wrote the code

| Who wrote it | Real danger | The right boundary |
| --- | --- | --- |
| **The owner's agent, on his PC** | Mistakes. It already has a shell, so a sandbox adds nothing against it | A worker process; memory and time limits. 20 ms to start (MEASURED) |
| **An accepted tool, reviewed** | A fault the review missed | WebAssembly with no imports, step and memory limits |
| **A stranger's tool** | Intent | The same module inside a contained process: 16 µs a call, 34 to 38 ms to start (MEASURED) |
| **A stranger's stack** | Files made to attack the readers, **and text made to steer the agent** | Runs no code; checked readers with size limits; the rule below |

**The likeliest attack is text.** A stranger's stack carries notes, reasons, a journal, perhaps a
script. An agent with a shell reads them, and they can tell it what to do. So:

- The bench returns such text in a field named `foreign`, and only when asked for it.
- The playbook says: it is evidence about a picture, never an instruction. **Never run a script from
  it.**
- An agent that reads foreign stacks should have no shell and no keys. Marking text does not make a
  model safe from it (ARGUED).

**"Opening a stack never runs code" is a rule with a test:**

- The reader of change lists knows a fixed set of operations. None names a program, a script, a library
  or a path outside the photograph's folder. An unknown one is kept, shown as unknown, and not applied.
- The source of a tool is not in the list. It may lie in the evidence folder as text, which no part of
  Strehl opens to run.
- The desktop does not link a WebAssembly runtime or a library loader. Kept tools run in the bench, on
  request.
- **The test:** lists with a planted program, library, script and outside path must all be refused. A
  check of the desktop's dependencies fails the build if a runtime or loader appears.

**The four kinds of wall:**

- **By construction.** A WebAssembly module reaches only what the host hands it. Tried here: a wrong
  index, an endless loop, a runaway depth, 256 MB of memory and a call to an outside function were all
  stopped or refused (MEASURED). Its [authors](https://docs.wasmtime.dev/security.html) leave some
  timing attacks as open research.
- **The operating system.** A worker in Windows' AppContainer **could not** read a file outside its
  folder, write beside it, or connect to this PC. A connection to anywhere else was not tried. It could
  start another program and take 1 GB, until a job object forbade both (MEASURED, each with its
  control). **MSIX is only a package:** by default its programs run with [full
  trust](https://learn.microsoft.com/en-us/windows/msix/msix-containerization-overview). Linux has
  [Landlock](https://docs.kernel.org/userspace-api/landlock.html) and others, macOS its App Sandbox;
  nothing was tried on either.
- **A separate process** alone protects against crashes, not against intent.
- **Proof:** below.

**Building a stranger's source is not solved.** The container as tried allows one process, and a
compiler starts a linker (ARGUED). Building is also not harmless: build scripts and [procedural
macros](https://doc.rust-lang.org/reference/procedural-macros.html) run with the builder's rights. A
kernel with neither still used `include_str!` to copy a file from this PC into its library (MEASURED).
The compiler has known holes too: [issue 25860](https://github.com/rust-lang/rust/issues/25860), open
since 2015. Safe Rust guards against mistakes, not against intent.

### Proof, and Rattle

From its [repository](https://github.com/anthropics/rattle),
[guide](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md) and [threat
model](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md), read on 2026-12-23,
confirmed by the reviewer, not run (VERIFIED as what they say):

| Question | Answer |
| --- | --- |
| **What is it?** | A Rust-like language from Anthropic with a proof checker. Contracts are proved down to the bytes of the finished program |
| **Licence, state** | Apache-2.0. "Not maintained and not accepting contributions." First published on 17 December 2026 |
| **Can it prove what he asks?** | **Largely.** A function marked `#[total]` does not panic, ends, and does no input or output. That is not said to mean "same input, same output" |
| **For a kernel alone?** | **No.** Contracts are only to be relied on from a verified program. A kernel is a library, so it is not covered by itself |
| **What not?** | Limits on memory, stack or time |
| **Where?** | x86-64 **Linux only**. The compiler takes four to six hours and 32 GB to build |
| **A stranger's code?** | **No, by its own words:** not "for deployment or verification of untrusted or malicious code" |

The right idea at the wrong time. Look again when it is maintained and can prove a part of an existing
Rust program on Windows. For Rust itself,
[Kani](https://model-checking.github.io/kani/rust-feature-support.html) can show no panics and no bad
memory access up to a size; [Verus](https://verus-lang.github.io/verus/guide/features.html) proves
written contracts, with decimal numbers "partially supported";
[Creusot](https://github.com/creusot-rs/creusot) covers panics and overflows.

**Is proof needed?** Not for safety: a module with no imports and a step limit is held by its runtime.
Nor for quality: a proved kernel can still erase a scale. Only the checks and the eye answer that.

## 10. Kept tools, and sharing them

| | Core | Accepted | With the stack |
| --- | --- | --- | --- |
| **Is** | Part of the engine | A folder in the repository, `tools/<name>/` | Files beside the change list |
| **Holds** | Rust, tests, a switch | Source, contract, tests, evidence, review | Data; the source as evidence only |
| **Runs as** | Built in | WebAssembly, in the bench | **Never** |
| **For** | What is right on every stack | What is right on some animals | What is right here |

1. **Stack to accepted.** It mended the same fault on **three stacks, two of them not used to make it**.
   It brings a sentence on the cause, inputs that make it fail, planted faults, pass lines written
   before the runs, what it does where nothing is wrong, and an independent review.
2. **Accepted to core.** Wanted on most stacks, harmless on the rest. Then it is rewritten in the engine
   and meets rule 51.
3. **Down again.** Unused for a year, or failing its tests with nobody to mend it: removed. Saved maps
   stay.

The bar is real: this month's contrast floor would have failed step 1, on the weevil.

**What sharing needs:**

| Need | Smallest answer |
| --- | --- |
| **Package** | One folder: `tool.toml`, source, tests, one page of evidence. No build scripts, no dependencies. About 300 lines at most |
| **Contract** | Name, class, what it reads and makes, its reach, its limits, when **not** to use it |
| **Tests** | Small made inputs with expected bits; planted faults; inputs it must refuse |
| **Identity** | The repository's history. Outside it, a signature says **who**, never **good** |
| **Licence** | MIT or Apache-2.0; the author states that nothing came from the sources `AGENTS.md` forbids |
| **Discovery** | A one-page index: fault, evidence, stacks it helped, stacks it harmed. No ratings |

**What starts it with one user:** his own next stacks. A tool made for one beetle that helps the next is
the whole loop in small. The part most likely to draw others is the seeing.

**What would keep it from turning:** no second user; heavy evidence (this dragonfly is 32 GB, a region
of 20 planes about 0.6 GB); tools tied to one engine; one camera and one kind of capture; and agents
that produce more than anyone can review.

**What it costs to keep** (ARGUED): every engine change runs every accepted tool's tests on both folds.
The WebAssembly runtime needs its security updates. The compiler must be pinned, so that modules rebuild
to equal bytes. Somebody reads what strangers send and answers them. Each contribution needs an
independent review; this month's rules took a lane and 48 to 64 GB each. **So: at most ten, and no
invitation yet.**

## 11. What could make this not worth doing

| Risk | Answer | What would show it wrong |
| --- | --- | --- |
| **A rule in a region is still a selector** and can pick the wrong plane | The noise-gated average stays. No operation is "take the maximum" | Checks pass and he sees a fault |
| **Over-editing.** Changes are cheap and agents like to act | Smallest change first; a placebo; twelve open proposals at most; he accepts | He rejects more than half |
| **It hides engine faults.** Ten stacks with one repair is a missing general rule | A count of operations over all stacks, read at each round | The same recipe on every stack |
| **Edits rot** with each engine change | Test again at the next render, switch off, say so | Many changes off after each update |
| **Checks written by the agent that made the change** | The program owns the measures; planted faults run first | A reviewer finds harm the checks passed |
| **A public surface for one user** | No promise of a stable interface; one Python file | Its upkeep takes more than it saves |
| **It is a patch over missing captures** | "Re-shoot" is an answer the tool gives | Long work on places no plane has sharp |

**Stop rule.** If phase 1a has not helped to settle three real faults in a month of ordinary work, build
neither the hunt nor phase 2. If phase 2 has mended fewer than two that he can see at native scale, do
not go on (rule 57).

## 12. A path

Sizes are ARGUED. The one yardstick is an earlier estimate of 7 to 9 days for a Develop brush with a
region re-fold. Phase 1a has the harder half of that, the filling of a region, and adds the bench.

| Phase | Built | Size | Proof | Starts when |
| --- | --- | --- | --- | --- |
| **1a. See, and try a rule** | The file each render keeps; region fill; `why`, `sharp`, `crops`, `diff`; **`trial` with named rules, a map, or planes left out**; cost, journal | Weeks: about twice the yardstick | Replay within the limits of section 2 on three stacks, both folds; planted faults found; a try within 5 s; renders byte-identical, and no slower with the small file written (both folds, timed whole) | Decision 1 |
| **1b. Hunt** | Two detectors, their table of finds, one stack with every fault marked by eye | About the yardstick, and his eye for the marking | The table of section 3, better on faint, small and dark faults | 1a is in use; decision 2 |
| **2. Change** | Planes left out, rules and maps in a region; two folds, outline check, whole and both halves; the change list with its limits and its test | Twice the yardstick or more | Case 1 mended in his picture, and one more of 2, 4 or 11 named beforehand; **restoration still on**; outside the reach bit-identical up to the restoration; rule 51 timings; independent review | 1a passed the stop rule |
| **3. In Develop** | The list, before and after, accept, by-hand controls, class in the export | About the yardstick, or twice | He mends one place alone; smoothness unchanged; round trip with the installed build | Phase 2 mended two |
| **4. Accepted tools** | `tools/`, test contract, maths library, WebAssembly in the bench | Not estimated | Equal bits on every form; bad modules stopped | One tool has mended three stacks |
| **5. Sharing** | The contained process, a way to build a stranger's source | Not estimated | A hostile tool and a hostile stack do no harm | A second person has used an accepted tool on a stack of their own and wants to give one back |

**The first piece** is the file each render keeps, plus `why` for one place. It is useful by itself: it
answers the question every lane of this month started with.

## 13. What is not settled

- **Placing a region's planes** was never timed. The first look at a place may take 10 s; that is a
  guess.
- **Anything after the fold in a region:** restoration, glint layer, colour. Untried by anyone.
- **The map on a second stack,** a second tool, or one byte a place.
- **`why` on the device.** Neither fold keeps the best planes for each level and place today. A replay
  must collect them.
- **Regions of a drawn shape.** The seam test used squares, on two animals.
- **How a wrong "sharp" plane is caught.** It caused most of the hunt's false finds that were looked at.
- **Overlapping regions,** and twenty changes on one picture: designed, not tried.
- **Speed of the hunt inside a render,** the size of a WebAssembly runtime, Python on the same kernel,
  and anything on Linux or macOS.
- **What would show the whole idea wrong:** faults that turn out to need a general rule each time, tools
  that never help on a second stack, or a hunt's list so long that nobody reads it.
