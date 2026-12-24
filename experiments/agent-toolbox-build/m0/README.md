# M0: help inside the tools, and the small made stack

Step M0 of [the agent toolbox](../../../docs/proposals/2026-12-agent-toolbox-4.md), after
[help.md](../../../docs/proposals/agent-toolbox-4/help.md) and the review of it. The engine is not touched.
**Not yet tried by a fresh agent: that is the step's own measure, and the root runs it**
([all it needs](measure/README.md); the answers lie there too).

## What stands

| File | What it is |
| --- | --- |
| `scripts/bench/help.py` | `help`: the one screen, a page of eight lines, the search, the tour, the guards. Its first lines tell the next builder what to write |
| `scripts/bench/__main__.py` | the same from a bare shell: `python scripts/bench`, `python scripts/bench fold`, `python scripts/bench "take a crumb off an eye"`, `python scripts/bench run fold` |
| `scripts/bench/planned.py` | the 17 calls that are not built, a line each, with the way by hand where [tonight.md](../../../docs/proposals/agent-toolbox-4/tonight.md) has none |
| `scripts/bench/made.py` | `made_stack()`: the beetle, drawn and written as a rig writes a capture |
| `scripts/bench/__init__.py` | the prototype's file. Added: two imports, `__all__`, `@call` over `window` and `fold`, their pages as docstrings, and words on what `Window` and `Folded` hold. No line that computes was changed |
| `scripts/test-help.py` | holds all of it together: 14 tests |

**For the next builder:** put `@call` over `def`, the name into `__all__`, a page into the docstring, and take
your line out of `planned.py`. Nothing else is wired by hand. The screen, the search, the refusal, the tour
and the tests find it. The ten rules stand at the top of `help.py`.

## The checks

"Card": a program built from main's source with the kept window, `BENCH_PROGRAM`, under the PC's lock.

| Check | Result |
| --- | --- |
| `python scripts/test-help.py`, no engine | PASS, 14 tests, 4 of them skipped and said so (MEASURED) |
| the same with the engine on the card: every example runs, its picture is on its page | PASS, 14 of 14 (MEASURED) |
| `python scripts/test-bench.py` (the prototype's own) | PASS, 4 tests |
| an argument of `window` renamed in the code alone | the test FAILS, as it must: 4 lines, among them `argument side is not on its page` |
| a public function without `@call`; a call without a docstring; a guard renamed | FAILS, each on a copy; the first two also inside the test |
| an attribute renamed in the code alone | FAILS inside the test (`places` of the made stack) |
| `measure/copies.py` | PASS: ran once whole; the two copies differ in the paragraph and nothing else |
| the made stack, bit for bit | PASS: the same hash in two writes, and with numpy's own fast instructions (X86_V3) switched off, which was read back. One PC, numpy 2.4.4. Another processor or system is UNVERIFIED |
| a second reader's decode of a shot (`rawpy`) against the file's samples | PASS: equal for the two shots that were tried, black 512, white 15360; the struck pixel stands at its place in one shot of four (3537 against 538 to 546) |
| the window's fold against the whole render, `w.worst` | 0.0 on the four-shot and on the single-shot stack; card and processor equal (MEASURED) |
| named places in the finished picture | PASS in the test for the pit and the crumb; scale and shift were fitted to three whole renders, and are true to about a pixel and a half at the corners |
| with the shelf lane's three calls laid in (its head 041ca4247, on a copy) | PASS: their pages are whole under this test, the search prints the shelf's own answer with its warnings, and *Not built yet* drops their names. Without `shelf/` help works |

## Which steps of the engine the made stack passes

VERIFIED from the engine's own report of one whole render of each pass:

- **Passes:** decoding; the journal; 16 of 16 groups assembled from four shots, none refused; all 16 planes placed;
  the fold on card and processor; the site lift; the glint layer; the plain picture; a kept window.
- **Does not pass: the optical restoration.** "0 usable in-focus tiles, at least 8 are needed": the picture is
  too small, so it is written without. No example of a later call may rest on it.
- **Falls back:** a group's offsets by its own windows need several rich windows, and the picture gives none
  or one. The engine takes its whole-frame measurement and the check of the group passes.
- `single` runs with `STREHL_PIXEL_SHIFT=off` only. `window` sets `remosaic` as the desktop does, and then the
  engine refuses: "no complete four-shot group is recorded". The page of `window` says so. Step S1 may want
  `window` to see it by itself.

## What the made stack is, and what it is not

A beetle of 1000 x 1250 px in 16 planes of four shots, with a journal, some 160 MB a pass. The planes grow by 3 %
and lie off their straight line by up to 14 % of that, as the measured curvature of real stacks does, and wander a
pixel. It has a dark shell with pits, two mirrors with glints four times over white, a hair over a gap, a crumb, a
foot torn off on one side, a leg cut by the frame, a foot with no light, black ground, one struck pixel, a scale,
and names for five parts. `crossed` is the same pose without the glints.

Left out, and `m.lacks` says it: a lens with faults, the disc of a true blur, turns between planes, lamp steps,
sway within a group, short exposures, hot pixels, dust, the camera's borrowed blue rows, two surfaces at a pixel
but for the hair, and **the fault put into the merge on purpose**, which `lost`, `w.why` and the hunt will need.

## The design says, I built

| The design | Built | Why |
| --- | --- | --- |
| 24 planes of 768 x 512 px "(a guess)" | 16 of 1000 x 1250 | At 768 x 512 the engine stops: "the fine tile grid does not fit in this plane". It cannot place planes under 960 px a side (DERIVED from its tile sizes, and seen) |
| holds a fault of the merge on purpose | not built | No call that would find it is built. One place is spoiled by the merge without help, see the measure |
| `help()` ends: sign every `stack` with `author=` | the line appears by itself once `stack` runs | A first screen should not speak of a call that is not there |
| the paragraph goes in when `stack` and `look` run | two texts, below | The measure needs one now, for the calls that exist |
| costs measured by the runs on this PC | seconds of the example, with the words that it ran beside whatever else ran | The seconds are no timing under rule 51. Before the first run it says *Not timed* |
| "which exclude each other today" as part of line 3 | said in the sentence of the argument where it is so (`without='pooled'` needs the processor) | Only one such case is known |
| `strehl help fold` names this door | not built | `strehl help` belongs to the command line's own parser, and `window` is already a command of the program, so the names collide. The texts live in Python. It needs a text made from the pages at build time and a test that it is fresh. ARGUED: small, and no agent needs it while the shell entry works |
| `help(S)`, `help(t)`, `help(c)` and others | `help(w)`, `help(a)`, `help(m)`: a window, a merge, the made stack | the others are not built; `help` reads any class of the bench that carries a docstring |
| words of the desktop, `SKILL.md`, the doors for other agents | not built | ruled out for now |

**H7** of the review, that the help speaks to a session with a shell, is noted and changes nothing here.

## Traps found

- **The check of a four-shot group reads one pixel past the picture's edge.** With a border that is black up to the
  edge every group was refused ("witness tiles disagree locally by 1.98 px"), and rebuilt by another path, with no
  error. The numbers under it: with four pixels cut off the same shots agree to 0.002 px. The made border now holds
  light for four pixels. Whoever writes synthetic shots meets this.
- **A place in the first plane is not a place in the picture.** The merge lays the planes on the middle one and cuts
  the edge that not all have, a scale of 1.0445 here: 25 px at the claws. The first draft pointed at the
  wrong spot and looked right.
- The engine will not write over a master that exists. A second run in the same folder ends at once, and the old
  picture still lies there.
- `without='pooled'` cannot run on the card. The refusal says it; the page now says it first.
- The example that a call shows in the search must not be the job of the measure, or the paragraph teaches the test.

## The paragraph for `AGENTS.md`

**Text for the root. The file was not edited.** For the day when `window` and `fold` alone are there, as the measure
uses it ([paragraph.txt](measure/paragraph.txt)):

> **Working on a photograph: the toolbox.** In this folder type `python scripts/bench`: every call on one screen.
> `python scripts/bench "take a crumb off an eye"` finds the call for what you want, or the way by hand. In a
> script: `import sys; sys.path.insert(0, 'scripts'); from bench import *`, then `w = window(folder, at=(x, y))`
> opens one place of a stack, and `fold(w, ...)` merges it again. Deleting shots, sending anything out, the rig
> and everybody's defaults cannot be taken back: `help('guards')`. Ask there before you write a tool.

When `stack` and `look` run too, the text of [help.md, section 1](../../../docs/proposals/agent-toolbox-4/help.md)
takes its place. A paragraph that names `stack` today would send agents to a call that is not there.

## Owed

1. The measure, by the root: four fresh agents on the job, then ten questions. The design wants the questions from
   somebody who did not write the help; those here are mine.
2. A review by somebody else, and the made stack's hash on a second PC.
3. `scripts/test-help.py` is run by hand, as all tests of this repository are. With every change of the bench it must
   be run once with `BENCH_PROGRAM` set, or the examples that merge are not checked.
4. When the shelf's lane lands: `shelf`, `use` and `put` into `__all__`; their lines may leave `planned.py`.
