# A toolbox an agent can program: repairs made for one specimen, saved with its stack

**Status:** Investigation. Nothing in this document is built. Not reviewed.
**Date:** 2026-12-23.
**Ledger row:** `quality-fixes-qf-agenttools-2026-12-23`.
**The owner's idea:** "an agent could work with the toolbox of strehl and build custom tooling on the
fly, saved with the stack ofc, to fix certain issues and make certain improvements, do high precision
editing". Not tools through MCP, he thinks, but "much more detailed integration of some kind".

Labels are the project's: MEASURED, VERIFIED (read in code or a source), DERIVED, ARGUED, UNVERIFIED.
**px** is a pixel of the finished picture. The merge works at half that size: 1 **merge px** is 2 px.
**DN** is the sensor's own number. A **plane** is one focus position. The **fold** is the merge.

## Summary for the owner

**Worth doing, in small steps, starting with seeing.** This month's hard faults were not found by a
better rule. They were found by looking inside the merge at one place. Each time an agent had to build a
private copy of the program and write tens of gigabytes to disk. That step should be part of Strehl.

1. **A workbench for one region.** Point at a place. It says which planes made it, with what weight and
   why, and shows the sharpest captured plane beside it. Change a rule and see the result in seconds.
   Today one look at a changed region costs a whole render: 57 to 91 s. Replaying the region in the
   real merge code took under 2 s here, once its data was read.
2. **Changes that act only inside a region.** Example: the glint discs behind the dragonfly's wing. A
   general rule cleared them and was refused, because it erased scales on the weevil. Held to the wing,
   it cannot touch the weevil, nor the rest of the dragonfly beyond its soft edge.
3. **"Custom tooling" is three things here.** A **recipe** (a named set of steps you or an agent can use
   on the next animal, always tested afresh there). **Computed data** (an agent's own script finds a
   mask or a list of planes; Strehl saves the result, never runs the script). Later, perhaps, a **small
   formula** that both the graphics card and the processor run with the same bits.
4. **All saved beside the photograph** as a list. Each entry has a before and after, a switch, and a
   class: choosing between your planes, restoring, or retouching. Nothing generated.
5. **You can do all of it by hand.** The agent uses the same operations through a Python library.

**What you would not get:** a stored program that thinks for itself when the stack changes. If you
retake planes, a simple change is re-tested by itself. One that rests on a script's result is switched
off and listed, and an agent has to run the script again.

**The main risk** is an agent that edits too much. In my own trial on one disc, the strongest setting
cleared it fully and also lowered fine contrast in 17 to 28 % of the places around it.

| Decision | My default |
| --- | --- |
| 1. Build phase 1, the workbench? | yes |
| 2. May an agent apply a change without you? | no: it proposes, you accept |
| 3. Retouching in the list, clearly labelled? | yes |
| 4. Anything generated? | no |
| 5. Name the classes used in an exported file's metadata? | yes |
| 6. Disk for the workbench's cache? | 20 GB, oldest removed first |
| 7. Formulas (phase 4) now? | no: only if two real pictures need one |

## 1. The cases

From the records of this month's lanes, in `experiments/quality-fixes-2026-12-18/` and the
[quality hunt's log](2026-12-quality-hunt-log.md). The last column is what the hand work cost.

| # | Case | What had to be seen | Stage | The specimen's own change | How one knows | By hand |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Out-of-focus glint discs, dragonfly wing | A disc has 1/14 of the skin's contrast and 18 times its light | Evidence | A contrast floor inside the wing | Light against the sharp plane; real things around it keep their contrast | 1,540 lines of scripts, 7 GB; review 48 GB |
| 2 | Lost dark skin at depth steps, jewel beetle | Coarse levels take planes up to 75 away | Evidence, coarse levels | The relative rule, on where it helps | Error against sharp planes: 0.203 to 0.103 | 62, 64 and 23 GB in three lanes |
| 3 | Yellow patch, beetle (2134, 1046) | Level 1 adds 29 DN; planes 0 to 8 outweigh plane 62 | Planes | Leave planes 0 to 8 out there | 83 DN falls to plane 62's 30 | part of 2 |
| 4 | Dark line round bright flakes | A plane joined with highlight frames counts as 10 times noisier | Evidence | Another noise weight at the outline | Outline darker than the raws: 20.8 % today, 0.9 % in the raws | one lane |
| 5 | Hot sites: dashed lines, one dash a plane | One site bright in every plane | Frames | A site list. Built, off by default | Sites over 20 DN: 35 before | one lane |
| 6 | Particle specks | One site, one frame | Frames | Reject. Built, off by default | Planted specks found | one lane |
| 7 | A knocked or slipped plane | One plane's placement against its neighbours | Placement | Leave it out, or shift it | Doubling gone; sharp plane agrees | hunt log Q77 |
| 8 | A light step between planes | Each plane's light on still ground | Frames | A gain for one plane | The step gone, nothing else moved | hunt log Q66 |
| 9 | Zipper between colour sites | The four site planes chose apart | Fold | None now: site lift mended it for all | n/a | general fix |
| 10 | Glint squares, green speckle | The split between glint and body layers | After the fold | Split or smoothing in a region | Squares counted: 43 on one stack | one lane, parked |
| 11 | Fibre, crumbs, flakes on the animal | Is any plane clean there? | Planes, else develop | Take a clean plane; else heal | A sharp plane shows the skin, or it is retouch | not mended |
| 12 | Legs sink into black ground | Leg light against ground light, animal's outline | Develop | Local lift tied to the outline | Ground stays exact black | by eye |
| 13 | Ground key blackens 0.76 % of the animal | The key's mask over the outline | Develop | A "never black here" mask | Animal px at black: count | found by a hunt |
| 14 | Faint patch on the ground | No plane is better there | Develop | A ground spot. Built | Below 0.02 nits | by eye |
| 15 | Veil beside a bright eye | Light spread 16 to 24 px: +79 to 108 % | Planes, region re-fold | A region re-fold | Light against the sharp plane | many lanes |
| 16 | Dark animal, framing | The finished picture only | Develop | Region tone; the Plate tool | The owner's eye | by eye |
| 17 | Soft head front | Sharpness against plane number runs off the end | None | **Re-shoot** | No plane is sharp there | found by a hunt |

What the table says (DERIVED from it):

- **Seeing is needed in all of them, and the merge's inside in at least eleven.**
- **Most changes choose between captured planes.** Few need new arithmetic: cases 1, 2 and 4.
- **Several are masks, lists or ranges**, not kernels: 3, 5, 7, 8, 11, 13, 14.
- **One has no repair.** The tool must be able to say "re-shoot".
- A region rule is the answer when a rule is right here and wrong elsewhere. When it is right everywhere
  (9), the engine should have it, and the toolbox must not become the place where such faults hide.

## 2. Seeing

### What a place must be able to say

1. **Why this value:** level by level, the planes with the most weight, their light, noise and share.
2. **What was captured:** the sharpest plane there, at the same crop and display transform.
3. **What was done after the fold:** restoration, glint layer, colour, ground key.
4. **Is it trustworthy:** noise from the one injected model, and how well the plane is placed.

"The sharpest plane" is itself a selector and can be wrong. So the report names the plane, shows its
neighbours, and says "not firm" when two far planes score alike.

### What exists today

| Tool | Gives | Lacks |
| --- | --- | --- |
| Desktop control, `strehl-control.py` | State, previews, commands with a revision check | Nothing from inside the fold |
| Region popover, depth rail | Planes near a place | Weights, levels, reasons |
| Region-only rebuild (P7d) | One region from fewer planes, exact outside | Refuses when the optical restoration is on, as it is for his four-shot stacks (VERIFIED) |
| Lanes' patched builds and replay scripts | Everything | Thrown away each time |

### Measured: one region today, and in a replay

Dragonfly, 151 planes of four-shot, master `754588422a1482eb`, RTX 5090, 32 threads. **All times are
rough: other lanes were at work.** The replay programs are scratch probes, kept for the reviewer.

| Step | Time | Note |
| --- | --- | --- |
| Whole render, nothing cached | 90.8 s | alignment 17, colour preview pass 13, fold 48, the rest 13 |
| Whole render, alignment cached | 56.6 s | still the whole picture: no region option exists |
| Region of 512 merge px, folded on the device | 0.18 s | 86 MB of device memory; first start adds 3 s |
| The same on the processor | 1.3 s | 0 of 3,145,728 values differ from the device |
| Region of 1,024 merge px, start and fold | about 1.4 s | 1.4 to 1.5 s in two runs, reading excluded |
| The picture's rows for a region, from the RAW archives | 5.0 and 5.7 s | 952 files, 2,560 of 6,400 rows, 8 threads |

**How large a region must be.** The fold drops its coarsest level when a side is under 1,024 merge px
(VERIFIED, `MIN_LEVEL_EXTENT`). A 512 px replay is therefore another merge: it was hundreds of DN off in
places. At 1,024, the middle 384 merge px were within 0.68 DN of the render at 99 % of values, 1.97 at
worst. At 1,408 the middle was within 0.01 (MEASURED). **So the smallest honest replay is 1,024 merge
px, 2,048 px of picture, and the usable part is its middle.** P7d argued that a crop would also measure
other gate thresholds. On this stack the region's own gate and the render's gave the same figures. One
stack does not settle it, so the render's thresholds are to be saved and used.

**Better still: use the difference of two replays,** with and without the change, and add it to the
picture. The border error then nearly cancels: 0.14 DN at 99 %, 1.5 at worst, on a change of 2,033 DN
at 99 % (MEASURED, 1,024 against 1,408).

### Where the region's data comes from in the product

Strehl keeps the sensor's numbers and never writes aligned planes. That stays. The workbench fills **one
region** and keeps that.

| | First look at a place | Next looks |
| --- | --- | --- |
| Reads | The archives, only the 64-row blocks needed | The region's cache |
| Work | Decode, place, join highlights, fold | Fold |
| Time | 5 to 6 s of decoding, plus placing: not measured. 10 s is a guess | about 1.5 s, or under 1 s with the device kept ready (DERIVED) |
| Disk | n/a | 3.8 GB for 151 planes, 7.5 GB for 300 (DERIVED) |

- **Size** (DERIVED): 97 % of placed values were whole numbers, so 16 bits hold them, with a short list
  for highlight-joined places. The noise plane follows exactly from the light and is not stored. That is
  24 bytes a merge px and plane.
- **Lifetime:** made on demand, in the program's cache folder, never in the capture folder. Default cap
  20 GB, oldest first. Losing it costs one refill.
- **Key** (rule 52): the running program's hash read at start, each archive's stored hash, the alignment
  map's hash, the settings that act before the fold, and the region. A changed fold rule does not touch
  the key, because placed planes do not depend on it. An installed update empties the cache.
- **What each render must keep:** its alignment map, colour correction, each plane's noise floors, gate
  thresholds, restoration fits and tone. Together under a few megabytes (DERIVED). Some of it is logged
  or cached already; it needs one file beside the photograph. Without it the first look must measure
  again, about 30 s here.
- **An instant answer to "why here"** would need the two strongest planes a place and level, saved by
  every render: about 120 MB a stack (DERIVED), plus render time nobody has measured. Not proposed.

### Measures that have earned their place

Each measure must find a planted fault before it may judge a repair (the project's rule).

| Measure | Its planted fault | How it can be fooled |
| --- | --- | --- |
| Light against the sharp plane | A disc added; 1 % light added | A wrong reference plane |
| Error against the sharp plane | A plane swapped, a blur | Noise counts as error |
| Fine contrast kept | A 10 % blur on known parts | Noise and disc rims count as contrast |
| Ground | A faint shape of known light | A real hair |
| Seam (section 3) | A lighter square; a hard-edged rule | A change that is an edge anyway |
| **Placebo:** the same change elsewhere | n/a | Must report no gain |

## 3. Changing

### The change list

A file of its own beside the photograph's edits, since the recipe file refuses unknown fields (rule 56).
Unknown fields are kept and written back. One entry:

```json
{ "id": "wing-discs-1", "name": "Glint discs behind the left wing", "class": "selection", "on": true,
  "stage": "evidence", "operation": "contrast-floor", "values": { "floor": 0.03, "levels": [0, 1] },
  "region": { "shape": "polygon", "points": [["..."]], "feather_px": 64, "mask_file": null },
  "anchor": { "planes": ["<file names>"], "size": [9504, 6336], "patch": "wing-discs-1.png" },
  "why": "Plane 9 and its neighbours outweigh the sharp plane 56",
  "checks": [ { "measure": "light-vs-sharp", "before": 5.3, "after": 1.8, "limit": 2.0 },
              { "measure": "fine-contrast-kept", "after": 0.90, "limit": 0.90 } ],
  "made": { "by": "agent", "accepted": null, "program": "sha256...", "script": "find-discs.py" } }
```

The entry illustrates the form. Order in the list is the order of work within a stage.

| Stage | Operations of a first set | Needs | Survives a re-stack? |
| --- | --- | --- | --- |
| Frames | Site list; leave a plane out; gain for a plane | Render | By file name |
| Placement | Shift or leave out a plane, in a region | Render | Re-tested; the fit has changed |
| Planes | Keep or leave out planes, by level; take one plane | Region replay | By file name |
| Evidence | A named rule with its values | Region replay | Re-tested |
| After the fold | Restoration strength, glint split, colour smoothing | Region, with the render's fits | Re-tested |
| Develop | Region tone, key mask, heal, spot, patch | Nothing | By position, checked with the small picture |

Most of develop's exists in `strehl-edit`: region shapes, heals, ground spots, and a plane range on a
region (`source_range`). The list extends that model. It should not become a second one.

**When something changes:**

| Event | What happens |
| --- | --- |
| Same program, same planes | Applied |
| New program | Checks run again. Pass: applied, marked "re-tested". Fail: off, listed, reason given |
| The fault is gone without the change | Offered for removal, so that old edits do not pile up |
| Planes retaken | Names matched. One missing: that change is off |
| Frame moved or scaled | The small picture is found again; not found: off |
| Values fitted from this stack | Never re-fitted silently. An agent or the owner asks for it |

The program must **never drop a change without saying so, and never keep one that fails its checks**.
A render with changes names them in its record. It leaves nothing in shared caches for other renders,
as `trial_setting` and `name_in_record` already do for trial switches.

### Seams

A rule that stops at a line changes which planes win on one side of it, at every level. Two ways to
soften the line were tried on the dragonfly, at seven levels, on a square of 384 merge px.

- **Fade the rule:** its strength falls to nothing towards the region's edge, at every level.
- **Fold twice, fade the results:** the region is folded with and without the rule, and the difference
  is added with a soft mask before the restoration.

The measure takes the change's step across a line and divides it by the step at the same line when the
rule holds everywhere. Over 1 means a step the scene does not explain. It scans lines from 120 merge px
inside the edge to 80 outside, since a fade can move a seam inwards. The hard test is a rule made to be
bad: "prefer dark planes". The table gives the worst line at four scales, 1 / 4 / 16 / 64 merge px
(MEASURED).

| Edge, width in merge px | Bad rule, all seven levels | Contrast floor, all seven levels | Bad rule, levels 0 and 1 |
| --- | --- | --- | --- |
| Hard | 1.74 / 1.81 / 1.61 / 1.50 | 1.03 / 1.02 / 1.02 / 1.00 | 1.20 / 1.00 / 1.16 / 1.09 |
| Fade the rule, 16 | 1.55 / 1.13 / 1.10 / 1.49 | 1.31 / 1.22 / 1.13 / 1.01 | 2.29 / 1.56 / 1.68 / 1.28 |
| Fade the rule, 32 | 1.07 / 1.30 / 1.19 / 1.60 | 1.06 / 1.22 / 1.09 / 1.01 | 1.00 / 1.00 / 1.23 / 1.00 |
| Fade the rule, 64 | 1.09 / 1.44 / 1.03 / 0.93 | 1.06 / 1.13 / 1.13 / 0.96 | not run |
| Fade the rule, 128 | 0.36 / 0.41 / 0.22 / 0.10 | **1.98** / 1.26 / 0.76 / 0.34 | not run |
| Fold twice, 32 | 1.00 / 1.41 / 1.48 / 1.79 | 1.00 / 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.19 / 1.12 |
| Fold twice, 128 | 0.87 / 0.86 / 0.88 / 1.17 | 0.86 / 0.90 / 0.89 / 0.71 | not run |

- **The measure sees the made seam:** 1.74, exactly at the edge. **It also has a blind side.** A square
  made 3 % lighter scored only 0.06 to 0.87, because the rule itself makes larger steps. So the check
  needs a second half: the change's step at the edge against the same step at moved outlines. That one
  found a square 0.3 % lighter: a step of 0.0029 against 0.0001 at most elsewhere.
- **The width must fit the coarsest level the rule acts on.** 32 merge px (64 px) served a rule at the
  two finest levels. A rule at all seven needs about 128 (256 px), so it does not fit a small region.
- **Neither way is free of seams by this measure.** The 1.98 is unexplained. Fading level by level, the
  usual way to join pictures, was not tried and is the first thing phase 2 should test.
- **My choice is to fold twice.** It serves every operation, also leaving planes out, and it leaves
  everything outside the region bit-identical as far as the fold, by construction. The restoration runs
  after it and may carry a little further: not measured. Its price is below.

### What a region costs the whole render

| | Device | Processor |
| --- | --- | --- |
| Off | nothing: no step is added | nothing |
| A rule on 512 merge px, two levels | 0.012 ms a plane of 14.7 (MEASURED) | 1.3 to 18 ns a place on one core (MEASURED) |
| The same over the whole picture | 1.5 to 3.2 ms a plane, 10 to 22 % of kernel time (MEASURED) | 0.02 to 0.34 core seconds a plane (DERIVED) |
| Fold twice, region of 1,024 merge px | 14 % more folding: about 1.5 s for 151 planes; 350 MB (DERIVED) | about 10 s (DERIVED) |

Wall time showed no difference in the first two device rows: 133 to 156 ms a plane with uploads, with
the rule and without. No extra file is read, because the planes pass through anyway. Several regions add
up. Nothing is listed or uploaded per place (rule 51). These figures are from probes with a hard edge,
not from a render.

## 4. Kernels for one stack

| | (a) Values of named rules | (b, c) A small formula | (d) WebAssembly | (e) Native plugin |
| --- | --- | --- | --- | --- |
| Same bits on device and processor | Yes, as today | **Yes: 0 of 3,145,728 differ** | Processor only | The author's burden |
| Speed | As today | See section 3 | Copies planes in and out | Fast |
| An agent can write and debug it | Very easily | Yes, in seconds | Needs a compiler | Needs a build of Strehl |
| Safe in a stack opened on another PC | Yes, it is data | Yes, if checked as below | Yes, sandboxed | **No** |
| Worst it can do | Choose wrong planes in its region | The same | Wrong pixels, long runs | Anything |
| Covers | 1 to 8, 10 to 15 | 1, 4, and the next odd one | Almost all | All |

**(b) and (c) are one thing here.** The probe took a formula in the shader's own language, checked it,
put it into the real fold shader, and ran the same text on the processor as a plain list of operations.

- **The shader compiler's own check is not enough.** It accepted formulas that overwrite the sums, clear
  the work memory, loop, or add their own entry point. A small check (one function, no memory, no loops,
  no branches, a list of allowed operations, 256 at most) refused all nine bad ones and passed both good
  ones, in under 1 ms (MEASURED).
- **The equality is not luck.** Plain division and the built-in exponential, both barred by the check,
  gave 46,078 and 32,970 differing values. A constant changed in its seventh decimal gave 207,487.
- **It re-keys itself.** The shader's hash changes with the formula, so its stored pipeline and
  self-test do not serve another. Compiling took under 10 ms, making the pipelines about 3 s. (Each
  equality figure here is from a region of 512 merge px, so six levels, not seven.)
- **What it cannot see:** neighbours, other planes, other levels. So it cannot express the relative rule
  of case 2. Its output is held to 0 to 1 and only weighs planes, so it cannot invent light beyond what
  the planes hold there (ARGUED, from the clamp to the frames' range).

**(d) and (e) stay refused.** [SYNTHESIS](../research/SYNTHESIS.md) chose built-in stages and no
WebAssembly: the copy at its boundary, missing memory features, no graphics access. Those points were
not re-tested, and nothing here overturns them. It also kept run-time joining of kernels for the
project's own, because a kernel that replaces another makes comparison impossible. What is new: a
formula on a fixed hook, with a switch, can be compared, and its equality on both processors is now
measured. `strehl-plugin` covers only focus measures, and the fold does not use it (VERIFIED).

### "Custom tooling on the fly": what that means in each design

**With named rules only, there are still tools:**

- **A recipe** is a named list of steps: how to find the fault, which operation, which values to try,
  which checks must pass. "Glint discs behind a wing" can be offered on the next dragonfly. It carries
  **the method, not the fitted value**. The project forbids carrying a fitted correction across scenes,
  and the disc rule shows why: its constant is a property of the scene, with room under a factor of 2.
- **A script with its result saved as data.** The agent writes any program it likes, outside Strehl,
  over the region's planes. It hands back a mask, a list of planes, a gain or a shift for each plane, or
  a patch of pixels. Strehl checks and saves that. The script's text is kept as evidence and never run.

**With formulas** the agent can also add a rule that Strehl does not have, and the stack carries it.

**What he would not get without general plugins.** Take an antenna that sways between planes. The repair
must follow the tip from plane to plane, solve for a smooth bend, and re-sample each plane. A formula
cannot: it sees one place in one plane. A script can solve it, and Strehl can apply the bends **if** it
has a "bend this plane here" operation, which it lacks. Even then the answer is frozen: a retake or a
moved region needs the script again. Only a stored program would solve it anew by itself. That is the
one thing found that only (d) or (e) gives. It is an argued example, not one of this month's faults.

## 5. The interface for an agent

### What others do

| Source | What it shows |
| --- | --- |
| [Zerene Stacker](https://zerenesystems.com/cms/stacker/docs/tips_for_retouching), [Helicon Focus](https://www.heliconsoft.com/focus/help9/english/HeliconFocus.pdf) | Retouch by painting from a source frame or another output. Helicon can show which source made a place, and keeps the retouch history in a project file. No rule is changed, no reason given |
| [Nuke BlinkScript](https://learn.foundry.com/nuke/9.0/content/comp_environment/blinkscript/cpu_gpu.html) | One kernel text for both processors. Its guide promises equal output on one maker's cards and limits it on another's. Equality has to be built, as Strehl's is |
| [OpenFX](https://openfx.readthedocs.io/en/main/Reference/ofxProcessingArch.html) | The host asks an effect which input area it needs for an output area. Each operation here must state its reach |
| [Lightroom's process versions](https://helpx.adobe.com/lv/lightroom-classic/desktop/process-and-develop-photos/develop-module-options.html) | Old edits keep their old engine until asked. Strehl does not keep old engines, so it must re-test |
| [Code execution with MCP](https://www.anthropic.com/engineering/code-execution-with-mcp) | Tools offered as a code library: 150,000 tokens fell to 2,000 in its example. It adds that running agents' code needs a sandbox |
| [CodeAct](https://arxiv.org/abs/2402.01030), [a 2026 test on 14 models](https://arxiv.org/abs/2608.06370) | Code against single calls: up to 30 % fewer steps in the first; equal or better on 11 of 14 models in the second, so not on all |
| [Voyager](https://arxiv.org/abs/2305.16291) | An agent that keeps working code as named skills gets further. That is the case for recipes |

The owner's guess fits this evidence. An agent hunting a fault asks hundreds of small questions, loops
over planes and compares crops. That is a program, not a series of tool calls.

### The proposal: one engine process, a thin Python library, files for pixels

- **`strehl bench`**, a mode of the existing program, holds one stack open and answers JSON lines. It
  keeps the device ready and the region cache open.
- **`strehl_bench.py`**, one file, wraps it. Pixels come as plain array files opened in place. A
  separate process means a crash in either does not take the other, and there is no binary module to
  rebuild.
- **The desktop** reads and writes the same change list. The control interface stays as it is, for the
  desktop. MCP stays possible and is not the main road.
- **No sandbox is claimed.** The agent's Python runs with the rights the agent already has. What Strehl
  protects is the stack: it only takes checked data and formulas from it.

What each call must obey:

| Need | Rule |
| --- | --- |
| Addresses | Finished-picture px before crop or turn; planes by file name, number as help |
| Numbers | A name, a unit and a label. DN before tone, nits after |
| Crops | One display transform for all crops of a set; origin, size and light factor in the file and its name |
| Dry run | `cost()` first: seconds, memory, disk |
| Budget | Given at the start; the bench stops itself and says what is left |
| Shared PC | Takes the project's lock when told where it is; holds nothing while idle |
| Resuming | Every trial is written to a journal; a new agent reads it and goes on |
| Playbook | One page: look, name the cause, try the smallest change, run placebo and checks, propose |

### The first twenty calls, for two cases

Case 1 is the disc at (6772, 1247). Lines marked `#=` are values measured with the probe or by the
lanes. The names are a draft.

```python
from strehl_bench import Bench
b = Bench.open("runs/dragonfly", cache="E:/bench", budget={"disk_gb": 5, "minutes": 20})        # 1
b.state()                 # program, planes, what the render kept, free memory, lock             # 2
p = b.place(6772, 1247)
p.why(levels=[0, 1])      # top planes a level, light, noise, share                              # 3
p.sharp()                 #= plane 56: 217 DN. Plane 9, the disc: 4,555. Picture: 1,145          # 4
r = b.region(center=(6772, 1247), size=768)
r.cost()                  #= decode 5 to 6 s; 3.8 GB                                             # 5
r.fill()                                                                                         # 6
r.crops(["picture", "plane:56", "plane:9"], light=1.0, out="look/")                              # 7
t = r.trial("contrast-floor", floor=[0.01, 0.03, 0.1], levels=[0, 1], feather_px=64)             # 8
t.table()                 #= disc 1,112 / 388 / 210 DN                                           # 9
t.kept("fine-contrast", outside="disc")   #= lower by over 10 % at 9 / 10 / 17 % of places       # 10
t[0.03].placebo(at=b.places_like(p, n=5))                                                        # 11
t[0.03].seam()                                                                                   # 12
c = t[0.03].propose("Glint discs behind the left wing", why=p.why())     # off until accepted    # 13
```

Call 10 is why the calls after it exist. Whether the lost contrast is disc rims or real veins is **not
settled** by that figure; the agent has to look at the crops before it proposes anything.

Case 3 is the beetle's yellow patch.

```python
b = Bench.open("runs/jewel-beetle", cache="E:/bench", budget={"disk_gb": 5, "minutes": 20})     # 14
p = b.place(2134, 1046); p.why()    #= level 1 adds 29 DN; planes 0 to 8 outweigh plane 62       # 15
p.sharp()                           #= plane 62: 30 DN. Picture: 83                              # 16
r = b.region(center=(2134, 1046), size=512); r.fill()                                            # 17
t = r.trial("leave-out", planes=range(0, 9), levels=[1], feather_px=64); t.table()               # 18
t.checks(["light-vs-sharp", "error-vs-sharp", "seam", "placebo"])                                # 19
t.propose("Yellow light from the first planes", why=p.why()); b.changes()                        # 20
```

The same from a shell, for anyone without Python: `strehl bench why <run> --at 2134,1046 --json`.

## 6. The owner's part

- **A list on the photograph,** in Develop, ruled like the rest: one row a change, with its name, class,
  region, and an on/off switch. One switch turns all of them off.
- **Hold a key to see before,** at native scale, same light. The view goes to the region by itself.
- **Accept or reject** each. A proposed change is off until accepted. His word is stored with it.
- **By hand:** he draws a region with the existing shapes, picks an operation from a short menu, turns
  one value, and sees the region redraw. "Why this place" is the existing region popover with more in
  it. Every row an agent makes opens in the same controls.
- **Smoothness:** the replay runs beside the view, never in its drawing thread. A slider shows the last
  finished replay. Smoothness is measured before and after, as for every desktop change.
- **A cached region must feel quick.** About 1.5 s is right for a trial and too slow for a slider. With
  the device kept ready it should come under 1 s (DERIVED). If it does not, the control is a row of
  tried values to pick from, not a slider.

## 7. Honesty

| Class | Meaning | Examples | Default |
| --- | --- | --- | --- |
| **Selection** | Another choice among captured planes and samples | 1 to 8, 15 | Allowed |
| **Restoration** | Arithmetic on captured light with a known model | Restoration strength, colour smoothing | Allowed |
| **Retouch** | Pixels from elsewhere in the picture, or set by hand | Fibre healed, ground spot | Allowed, labelled |
| **Generative** | Pixels from a model trained on other pictures | None | **Refused by the program** |

- **The program sets the class from the operation.** An agent cannot choose it. A patch of pixels handed
  in from a script is always retouch.
- **Selection can mislead too.** Leaving out planes can remove a real hair. So each entry says what the
  captured planes show there, and which planes were left out.
- **Tone** (region exposure, the ground key) is develop, as today, and is not counted as retouch.
- **Export:** the list stays in the project; the file's metadata gets one plain line, such as
  "Selection: 3, retouch: 1 (0.02 % of the picture)". The [IPTC list of source
  types](https://cv.iptc.org/newscodes/digitalsourcetype/) has fitting terms: merged frames without
  generative AI, and human edits with non-generative tools. Signed content credentials are not proposed.

## 8. What could make this not worth doing

| Risk | Answer | What would show it wrong |
| --- | --- | --- |
| **A rule in a region is still a selector** and can pick the wrong plane | The noise-gated average stays. No operation is "take the maximum" | Checks pass and he sees a fault |
| **Over-editing.** Changes are cheap and agents like to act | Smallest change first; a placebo; a limit of twelve open proposals; he accepts | He rejects more than half |
| **It hides engine faults.** Ten stacks with one repair is a missing general rule | A count of operations over all stacks, read at each round | The same recipe on every stack |
| **Fitted constants** | Recipes carry methods. Checks run on every stack | A recipe passes its checks and harms a new animal |
| **Edits rot** with each engine change | Re-test, switch off, say so | Many changes off after each update |
| **Checks written by the agent that made the change** | The program owns the measures; planted faults run first; an outside review for new operations | A reviewer finds harm the checks passed |
| **A public surface for one user** | No promise of a stable interface; one Python file, a format number | Its upkeep takes more than it saves |
| **It is a patch over missing captures** | "Re-shoot" is an answer the tool gives | Long work on places no plane has sharp |

**Stop rule.** If phase 1 has not helped to settle three real faults on his pictures in a month of
ordinary work, do not build phase 2. If phase 2 has mended fewer than two that he can see at native
scale, do not go on (rule 57).

## 9. A path

Sizes are ARGUED. An earlier estimate, for a Develop brush with a region re-fold (case 15), was 7 to 9
days; phases 2 and 3 contain it.

| Phase | Built | Hand work it replaces | Proof | From the owner |
| --- | --- | --- | --- | --- |
| **1. See** (days) | `strehl bench`: open, why, sharp, region fill, replay as it is, crops, cost, journal. The small file each render keeps | Patched builds, dumps of 7 to 64 GB, most of 1,540 lines | Replay equals the render within the stated limits on three stacks, both folds; planted faults found; renders without it byte-identical | Decisions 1 and 6 |
| **2. Change, in the bench** (one to two weeks) | Planes and evidence operations in a region; seam, placebo, checks; the change list; a full render that applies it | Global switches used for local faults | Cases 1 and 3 mended on his pictures; outside the reach bit-identical; timings by rule 51; independent review | Looks at two pairs |
| **3. In Develop** (one to two weeks) | The list, before and after, accept, by-hand controls, class in the export | Reading crops from a folder | He mends one place alone; smoothness unchanged; round trip with the installed build | Uses it; decisions 2, 3, 5 |
| **4. Formulas and data** (only if needed) | The checked formula; masks and per-plane data from scripts; recipes | A patched engine for each new rule | Device equals processor on made stacks and real ones; bad formulas refused; a hostile file opened safely | Decision 7 |

Masks from scripts can come forward into phase 2 if a case needs one: they are data and carry no risk of
code. The formula is last on purpose. It is the cleverest part and the least needed.

**Phase 1's first piece** is the file each render keeps, plus "why here" for one place. It is useful by
itself: it answers the question every lane of this month started with.

## 10. What is not settled

- **Placing a region's planes** was not timed. The first look's 10 s is a guess around a measured
  decode.
- **The stages after the fold in a region.** The restoration fits the whole picture. A region must use
  the render's fits; whether it then equals the render is open. Until shown, a full render decides, and
  the workbench shows the fold's result.
- **One stack, one animal.** Every replay figure is from the dragonfly, and most from one part of it.
- **Processor equality** was shown for the fold with a hard and a faded region, not for folding twice.
- **Reach.** With the contrast floor at all seven levels, fading over 32 merge px, the change still
  moved values by up to 7.8 DN at 65 to 128 merge px outside the region, and up to 0.7 beyond 256.
  "Nothing outside changes" is exact only when results are faded, not when the rule is.
- **Seams on a flat, dark body** were not tried. That is where an eye would find one first.
- **The disc trial** is one place. The lane's own rule worked at another level and was judged on far
  more.
