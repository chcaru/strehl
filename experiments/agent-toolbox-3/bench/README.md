# The count behind Part two of agent toolbox 3

What the lanes of the round of 2026-12-18 built before they could ask their question, what they asked
again and again, where the bench cost them hours, and what became of every switch. The proposal that
leans on it is [Part two](../../../docs/proposals/2026-12-agent-toolbox-3-part-two.md).

Labels: MEASURED (a script here counted it), VERIFIED (read in the record or the code named), DERIVED,
ARGUED, UNVERIFIED. Nothing was rendered, built or timed for this count. Records are named without their
folder: they lie in [`experiments/quality-fixes-2026-12-18/`](../../quality-fixes-2026-12-18/), reviews
under `reviews/`.

## Method, and what it cannot see

[`count.py`](count.py) reads the scripts and patches of every lane folder at `4dd9aac6e` and sorts each
by its file name and by its own first words. Command, from this folder:

```
python -B count.py ../../quality-fixes-2026-12-18 > tables/count.txt
python -B count.py ../../quality-fixes-2026-12-18 --files inside     # the files behind one kind
```

- It sorts by words. A script may count in two kinds, and a few are in the wrong one. The lists behind
  *inside* and *made* were read through by eye and hold a few strays (a survey reader's replay, a colour
  lane's own dumps). **Read the numbers as sizes and not as exact counts.** A review read ten lanes again
  by hand: 8 of 60 answers differ. A number for the difference of two pictures was needed by all ten, not
  by the seven counted; *opened the fold* is overstated.
- 792 files have no kind. The review's word search over all lanes finds more needs that are not in the
  table: placement maps in 34 lanes, reading finished AVIF files 31, finders over a whole picture 23,
  timings under rule 51 20, driving the desktop 17, laying two pictures on each other 16, the depth map 14, a
  stack with planes left out 14 (MEASURED by the review, sizes only).
- It counts what was committed. Scripts left in scratch folders are missing.
- Three lanes are not in it, because their folders are not on main: `qf-finewinners` and its review, and
  the two that run now, `qf-c27` and `qf-pitfloor`. They were read by hand, and nothing of them was
  copied.
- A copy is not always waste. A review that writes its own ruler on purpose is doing its work.

## 1. What each lane had to build first

87 folders hold scripts: 51 lanes and 36 reviews, 1,626 files, 136,044 lines. Of these, 834 files and
78,291 lines are of at least one of the seven kinds below (MEASURED, [table](tables/count.txt), which
also has the numbers lane by lane).

| Kind | Lanes (of 51) | Reviews (of 36) | Files | Lines | Examples |
| --- | --- | --- | --- | --- | --- |
| A render driver: lock, ticket, own map and cache, memory watch, hash | 41 | 27 | 140 | 22,810 | `qf-step34/scripts/render.py`, `qf-specks/scripts/run.py`, `qf-hazefloor/scripts/lane.py` |
| What differs between these two files, and where | 40 | 27 | 245 | 18,483 | `qf-depthwin2/scripts/cmpmaster.py`, `qf-flakeline/cmp.py`, `qf-restack/scripts/samepixels.py` |
| Crops side by side: one place, one scale, one light | 37 | 24 | 120 | 6,569 | `qf-glintring/sheet.py`, `qf-hotguard/crops.py`, `qf-veilbuild/scripts/pcrop.py` |
| An input whose answer is known, or a control | 37 | 21 | 164 | 15,020 | `qf-specks/scripts/speckplant.py`, `qf-haze/scripts/truth.py`, `qf-javanicahunt/scripts/plant.py` |
| Single captured planes or shots beside the picture | 30 | 26 | 231 | 20,781 | `qf-javanicahunt/scripts/raws.py`, `qf-flakeline/raws2.py`, `qf-glintring/planescan.py` |
| The fold opened: a dump, or the fold written again | 13 | 12 | 68 | 8,739 | `qf-haze/scripts/fold.py`, `qf-veil/scripts/dumplib.py`, `qf-fusion/scripts/finishdump.py` |
| The code broken on purpose, to test the tests | 8 | 14 | 36 | 2,320 | `qf-hazefloor/scripts/mutants.py`, `qf-keyarea/scripts/mutate.py` |

**How much is the same text again** (MEASURED): 121 files say in their own first lines that they were
copied or adapted. 127 Python files of 30 lines or more share at least six lines in ten with an older
file of the same name in another lane: 18,714 lines. `render.py` was copied 15 times (3,947 lines),
`run.py` 13 times (3,108), `arms.py` 6 times (1,453).

**How often the fold was opened with a patch of its own** (MEASURED for the switches, VERIFIED for the
use): nine switches that write out something of the fold's inside stand in the patches and Rust files of
seven lanes and one review. `STREHL_DEPTH_STEP_DUMP`, `STREHL_QF_FINISH_DUMP`, `STREHL_QF_FRAME_DUMP`,
`STREHL_QF_PREVIEW_DUMP`, `STREHL_VEIL_SEAM_DUMP`, `STREHL_HAZE_DUMP` and `STREHL_FINISH_DUMP` were made
for one lane each and are not on main. `STREHL_PYRAMID_WEIGHT_DUMP` and `STREHL_OPTICAL_RESTORE_DUMP`
are on main; the first writes the winner, its share and the gate's blend for each scale, on the
processor's fold only. It did not fit the memory rule when `qf-fusion` wanted it ("A finish dump, not a
weight dump"). The language round and the ports round added two more, a tap and a second fold. Three
lanes used an older lane's dump again (`qf-veil-surface`, `qf-hazerule`, `qf-pitfloor`); the last is the
first to write down how anybody can.

**Shared tools were already there, and nobody used them** (MEASURED by a text search of the round's
folders for their paths). `scripts/second-subject.py` (2026-11-28) renders arms of a stack with a cache
for each and runs its control first. `scripts/crops.py` (2026-08-26) and `scripts/crop_set.py`
(2026-08-25) cut crops of several arms. No record and no script of the round names any of them. Why is
ARGUED: they know neither the lock nor the ticket nor the memory rule, the first renders each arm three
times over, and no brief names them.

## 2. The questions asked again and again

VERIFIED by reading the records named. The last column is the piece of Part two that would answer it.

| The question, as a photographer would put it | Asked by | Answered by |
| --- | --- | --- |
| Is this mark in the frames, or did the program make it? | javanicahunt, javanicafinish, closeupfinish, flakeline, glintring, sternocera, hairspeckle, fringes, specks, hotsites, unionnoise, c27, pitfloor | `window`, `referee` |
| Which step makes it? One step off, then the next | javanicahunt (the clamp), glintsquares (glint layer, restoration), closeupfinish (roll-off), fusion, chroma, flakeline, haze, hairspeckle, pitfloor (seven suspects) | `fold(..., without=...)` |
| Which plane did the merge take here, and at which size of detail? | haze, hazerule, veil, veilseam, fusion, depthwin2, restack's review, finewinners, pitfloor | `fold`, field `winner` |
| What differs between these two pictures, where, and is it better there? | nearly all (40 of 51) | `look(..., beside=...)` |
| With the switch off, is it today's picture to the last bit? | every lane that built a switch | `look(..., beside=...)` |
| Do the graphics card and the processor give the same picture? | hazefloor, hazerule, fusion, cutoff, gate, pinned, specks, hotsites, glintring, c25, c26 | `fold(..., on='both')` |
| Would I have seen it if it were there? | javanicahunt, specks, hotsites, glintring, glintsquares, unionnoise, chroma, review of finewinners | `made` |
| Does it harm another animal? | glintring (8 stacks), hazefloor (8 subjects), darkskin (8 pictures), chroma, veilbuild, huekeep | the recipes of the other animals |
| Do my places still hold on the new master? | agent-develop scarab, sternocera, cyphogastra; restack; javanicafinish (union against one pass) | the recipe |

## 3. Where the hours went to the bench and not to the problem

| What happened | Lanes, with the record |
| --- | --- |
| **Waiting.** In five run ledgers 666 of 1,106 minutes were spent waiting for the device with nothing running; what ran took 164 | MEASURED by the lab note, [`lab.md`](../../../docs/proposals/agent-toolbox-2/lab.md) section 2 |
| **A whole render to look at one place.** 57 to 91 s for a crop of a few hundred px, each time under the lock | `lab.md` section 3; all lanes with a driver |
| **The processor's fold of a whole four-shot stack does not fit beside other work.** Stopped by the memory watch | `qf-cutoff` (scarab and product, four tries), `qf-gate` (set C), `qf-fusion` (two tries), `qf-glintsquares`, `qf-hazefloor` (33.5 GB held at the first plane), and the integration of candidates 20, 23 and 24. So the check of "both folds" is still owed for several switches |
| **The clamp off at each level: never obtained**, two tries, 9.5 and 9.8 GB left | `qf-javanicahunt` |
| **One's own analysis took one's own render down** | `qf-glintsquares` (6 GB outside the lock), `qf-chroma`, `qf-pinned` and `qf-depthwin` (a build or tests beside a render) |
| **The lock held by mistake**: a whole stack folded on the processor, 17 minutes | `qf-hazefloor`, slips |
| **A broken line left in a source file** when the memory watch stopped the script that breaks code on purpose | `qf-hazefloor`, slips |
| **A place written in the wrong scale or the wrong turn.** A speck's track first given as 550 and 318 px, then 598 and 322, since the finished picture is scaled to 0.9905. Points typed through two or three scales, some 250 px off | `qf-c27.md`; the friction list of the Cyphogastra developed by an agent |
| **Two pictures that do not lie on each other.** The union is cut 1 % tighter than one pass, so a registration had to be fitted. The second run's frame moved by 3 rows and 1 column, so `compare.py` had to be written | `qf-javanicafinish.md`; the scarab's record, addendum |
| **Not knowing what a render was made with.** A first picture was developed for hours from the render with the glint layer off, "and nothing in its folder said so". Three times an old picture passed for a new one | the records of the scarab and the black beetle in [`agent-develop-2026-12-24/`](../../agent-develop-2026-12-24/) |
| **The wrong baseline.** Against a kept master of candidate 20 the switch seemed to move glints by up to 63 %. So did the render with the switch off: the builds in between had done it | `qf-specks.md` |
| **Arms that differed in more than the question.** "13 % more detail" was one arm's placement; thinned stacks were restored by different amounts | `qf-sternocera.md` and `lab.md` section 2 |
| **A control that could not fail, or cried at everything** | `qf-hazerule` (a first control that did not fail), `qf-specks` (a dust test that called every control dust), `qf-hotsites` (a witness's false alarm, withdrawn) |

The nights lost to rule texts, a power cut and worktree storage are left out: no tool of this proposal
gives them back.

## 4. Every choice that became a switch

VERIFIED in the records and in main's code at `4dd9aac6e`. "Owed" is what its own record or review says
is missing before it may be on by default.

| Switch | Seen on | What became of it | Owed |
| --- | --- | --- | --- |
| `STREHL_GROUP_CHECK_GAIN` | one close-up, groups refused when the light moved | **Default** (candidate 20), after review and timings | nothing |
| `STREHL_HIGHLIGHT_PINNED_HUE` | green-gold scarab, violet inside white | Switch `lift` first. The desktop drops such switches, so nobody could use it there. Then `auto`: **the engine decides for each frame. Default** (candidate 22) on the owner's yes | nothing |
| `STREHL_RESTORE_STEADY_CUTOFF` | a close-up | On main, off. "As built, not to be turned on" | a new form |
| `STREHL_SITE_HITS=reject` | published grounds; later used on two animals in one night | On main, off. Reviewed fit | timings, the processor's fold, an output file that says the switch was on |
| `STREHL_HOT_SITES=stack` | Cyphogastra's dashed lines | On main, off. A mirror-like beetle showed 19 false sites of 104; two guards added | timings, the processor's fold, a rule for the ground key's threshold; coloured light that rests is a known limit |
| `STREHL_PYRAMID_COARSE_EVIDENCE=relative` | Cyphogastra's hazy skin | On main, off. False green patches on the next beetle. Now a laboratory control | to be removed once its floor is decided |
| the same, `=relative-contrast` | the same, from the review | On main, off. "Fit to be the haze rule's only form" | **the processor's fold on a stack with short exposures**, timings, a real smooth shell beside a strong glint, the switches together |
| `STREHL_GLINT_LAYER_RING=layer` | black beetle's square glints, 375 to 16 | On main, off. Review: fit as default once the owed runs pass; misses its own glow limit on four of eight | timings, whole stacks on the processor's fold, the device tests |
| `STREHL_GLINT_LAYER_RIM=measured` | thin outlines, 407 to 96 | On main, off. Coloured edges on one beetle: a switch only | not offered |
| `STREHL_PYRAMID_COARSE_LIMIT` | Cyphogastra's haze | **Refused**: no setting passes. The rule of relative evidence came out of it | |
| `STREHL_HIGHLIGHT_VARIANCE=rank` | a dark line round white flakes | **Refused in this form**: darkens the dragonfly's brightest places | |
| `STREHL_HIGHLIGHT_FOLD_KNEE` | speckle beside a white stripe | **Refused**: hides the fault and costs violet. The review found the cause | |
| the depth window, a build of its own (`STREHL_QF_DEPTH_WINDOW`) | the dragonfly's cluster | **Stopped** on the owner's word after two lanes | |
| `STREHL_DEPTH_STEP` | a veil at the weevil's eye | **Refused**: a tenth of the veil, new blotches on another weevil | |
| `STREHL_VEIL_SEAM` | the same veil | **Parked** as a patch: a gain on the close-up, a stepped dark line in it, mixed on the dragonfly | a stack made for it |
| `STREHL_CHROMA_FILTER=guided` | a moth's edges | **Closed** unreviewed. (The name is older; main has another value of it) | |
| `STREHL_HDR_SHOULDER=hue` | the dragonfly's cyan glints | **Closed**: the owner keeps today's curve | |
| `STREHL_HDR_CURVE_NEGATIVE=odd` | rims in the HDR file | **Refused**: further from the truth than today | |

**18 rows, 17 names: 2 became defaults, 7 wait on main switched off, 9 did not get in** (DERIVED from
the table). Fixes without a switch (the read-ahead, Develop's Plate tool and Keep areas) are not in it.

**Rules that never became code.** The piece rule for dark skin failed on the first unseen close-up
(`qf-darkskin.md`), and its problem was then solved by a hand: the Keep area. A contrast floor for the
two finest scales dimmed 10 of 53 real things and was turned down (the review of `qf-finewinners`); its
idea came back as the haze rule's floor, where 59 of 59 real things kept their light and 11 of 83 false
blocks stay (`qf-hazefloor.md`).

## 5. The two pieces that run now, as read

`qf-pitfloor` was read in its worktree while it ran. Of what follows only `tables/kept.txt` is committed
there; the rest is reported as the lane had it, not reviewed, and may change.

- `scripts/window.py`: a rectangle of a stack, placed planes, the plane taken at each scale, and the
  finished crop, as arrays. It renders the whole stack for it. It needs a build with a hook that
  `add-dump.py` writes into the source and takes out again. "Which plane was taken" comes from a second
  fold in Python, which knows some switches and says how far it is off.
- `scripts/referee.py`: how much of the grain that two neighbouring planes share a picture still has.
  Two exposures are used so that their noise cancels, with the plane moved 9 px and a plane 24 away as
  controls. Known inputs were tried first (`tables/referee-known-inputs.txt`): the plane itself 1.00, a
  slip of 1 px 0.80 to 0.83, a blur of 1 px 0.72 to 0.77, an added step of 30 %
  1.00 to 1.02, the mean of all planes 0.29 to 0.35, a flat fill 0.00, **a sharpened copy 1.24 to 1.28**.
- `tables/kept.txt`: at all twelve places looked at, on two animals, the single planes hold the grain
  and the merge loses part of it.
- `tables/beF-first.txt`: one run, ten arms, four places. With the clamp off the kept share reads
  -27,565 and 10,728,049 at two of the places. Whatever the reason, a judge must be able to say "I
  cannot judge this".
- Its first "best possible" arm was picked by the referee's own measure and then scored by it. The lane
  withdrew it.

`qf-c27` keeps its mixes of switches as Python dictionaries in its driver (`run27.py`). That driver, its
record and the developed pictures are the only places that say which animal got which mix.
