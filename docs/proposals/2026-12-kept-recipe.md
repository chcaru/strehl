# A kept recipe: the end of an investigation as a file that the engine runs alone

**Status:** Proposal

## Summary

**Can the toolbox end in something the engine runs by itself, with no Python and no compiler? Yes.**
Python stays the workshop. What leaves it is a small folder, a *kept recipe*: settings, masks and other
data, and where needed a short shader text, which the graphics driver turns into a program in about a
second.

**Much of it exists.** Strehl already merges from a recipe file, and lays kept pixels through a mask
when it develops. Missing: one file that joins the two, one command, and a few small steps.

**What I tried.** The green scarab's glint mix, on one place of 2,048 px: Python wrote one data file,
then today's Strehl made the picture alone. In the crop I looked at, nobody could tell them apart. By
number it **missed my strict line**: 106 of 41,954 mixed px were over it, the worst by a seventh of one
step of an 8-bit picture. The cause is known, and so is the cure.

**What the engine should gain, in order:** 1. one file, one command; 2. a step that mixes two merges by
a mask; 3. one merge using another's sharpening; 4. replaced shader functions in the merge (built as a
study, not merged); 5. shader text for the look of the whole picture. With 1 and 2 the glint mix runs
without Python; with 5, so does the green scarab's chosen look.

**What stays in Python:** finding, measuring, comparing, asking you. Porting it means some 25,000 lines
and several large libraries, and a compiler again for each new idea. I advise against it.

**Four questions, one word each** (my answer): build 1 and 2 now? (yes) Shader text, not plug-in
modules? (yes) May a recipe hold finished pixels where nothing better exists, marked? (yes) Desktop
button now or later? (later)

---

Labels: MEASURED (run here), VERIFIED (read in code or record), DERIVED, ARGUED, UNVERIFIED. The
prototype: [record](../../experiments/agent-toolbox-6/kept-recipe/README.md). It builds on [toolbox
4](2026-12-agent-toolbox-4.md), the
[recipe's first stage](../../experiments/agent-toolbox-3/recipe/README.md) and the [sockets study](../../experiments/agent-toolbox-5/sockets.md) with its
[review](../../experiments/agent-toolbox-5/review-sockets.md).

## 1. What there is today

VERIFIED on main `8ee51d3b3`, by reading:

| Part | What it does | What it does not do |
| --- | --- | --- |
| `strehl stack DIR --recipe FILE` | Refuses another stack. Sets the merge's switches and options. Writes marks and debts beside the picture | `[develop]`, `[fold]` and `[[hand]]` are kept as text; nobody acts on them. Another program or placement is only a warning |
| `strehl develop --recipe SETTINGS --layers DIR` | Lays up to 64 kept layers, light and mask, before or after the curve. Refuses a changed, missing or wrong-sized file. Carries marks on | Writes no linear master. Is a second command with a second file |
| Plate, in Develop | A frame past the photograph's edge, in black; quarter turns | |
| `strehl window --rule TEXT` | Runs a checked shader function inside a kept window | Windows only; one function, `bounds`, of the four designed |
| `finish.json` beside a kept window | Holds a whole render's restoration, and a window can take it | A whole render can neither leave one by itself nor take one |
| Branch `impl/tb5-sockets` | Any function of the merge's shader replaced by name, from text | Not merged. Its review asks three things first |

So there are two static halves, a merge recipe and a develop recipe, with nothing that joins them.

## 2. Stock

Routes: **today**; **data** (made once, the engine applies it); **text** (shader text, no build:
about 1 s to compile, MEASURED in the sockets study);
**build** (new Rust, once, for everybody).

### The green scarab's chosen finish, A2

| Step | Now | Route | Hangs on |
| --- | --- | --- | --- |
| Three merge switches, placement | static | **today** | the stack |
| Stand upright, 400 px black frame | Python | **today**: Plate | the frame |
| Outline: matte, rim, four hairs, held to the chosen one | Python finds it | **data**: one mask. A black layer after the curve lays it today, and it is the same arithmetic | the placement |
| Ten crumbs found, 15 places left alone, ten fills | Python finds and draws | **data**: a layer before the curve; 0.14 % drawn | this master |
| Level map, 90 px wide, one value per 8 px | Python | **data**, about 3.8 MB (DERIVED); nothing in the engine reads it yet | this master |
| The look: light parted by size, one curve, colour eased, gleam, relief | Python | **text**: sums at each pixel and blurs of 1 to 10 px. Develop's own tone cannot say it | nothing: it is a rule |
| Files: 16-bit TIFF, JPG, small JPG | Python | **today**, but the JPG's noise in the last half step differs | |

Only the look has no home. Until it has one, its result can be frozen as a layer after the curve: at
most
361 MB (DERIVED, 6 bytes for each of 60.2 million px), true for this one master, and dead for changes.

### The glint mix

| Step | Now | Route | Hangs on |
| --- | --- | --- | --- |
| Two merges of one stack on one placement | two commands | **today**, two recipes. One file: small **build** | the stack |
| Both with one restoration | impossible (rise 1.67 against 1.64) | small **build**: write it, read it | the stack |
| The mask: a rule on both masters, then 40 discs by hand | Python | **data**: one mask. The rule could be **text** later | the placement, nearly |
| `cure + (on - cure) x mask` | Python | **today** as a layer, nearly exact (section 6). Exact: small **build** | |
| All three cures in one merge, so that no mix is needed | refused by the engine | **build**, and a study first | |
| The finish | as above | as above | |

*Nearly*: a new merge on the same placement leaves every glint where it was, but the rule read the light
of these two masters. The mask is then to be looked at again (ARGUED).

**Why the last wall is no text patch.** The pit cure reads the stack twice and weighs with each plane's
own noise; the one-exposure rule changes that noise. The refusal stands in Rust
(`pyramid-pit-floors.rs`), because nobody has worked out what the two mean together. That is a question
about the method, and no door answers it.

## 3. The kept recipe

**One folder.** Text that can be read, and data named by its own SHA-256:

```
green-scarab-glints.kept/
  recipe.toml        what to do, in order, and why
  text/              shader functions, one file each
  data/<sha256>      masks, layers, maps, the placement, the restoration, the proof
```

It is the format of `--recipe`, one number up, so there is one format. A shortened example, to show the
form; it was not run, and `…` stands for the rest of a hash or a name:

```toml
format = 1
needs = ["render", "mix", "develop"]     # an engine that lacks one stops and names it

[stack]
label = "green scarab"
files = "7b34a63a…"                      # another stack: stop
placement = "data/99f1f078…"             # the map itself; another map: stop

[[render]]
name = "skin"
glint_ring = "layer"
haze = "relative-contrast"
strikes = "reject"
pits = "two-reads"

[[render]]
name = "glints"
glint_ring = "layer"
haze = "relative-contrast"
strikes = "reject"
STREHL_PYRAMID_ONE_EXPOSURE = "on"       # has no short word yet
STREHL_SITE_LIFT_DETAIL = "whole"
restoration = "skin"                     # needs gain 3
patch = { file = "text/…", sha256 = "…", replaces = ["…"], over = "…" }     # needs gain 4

[[step]]
do = "mix"
over = "skin"
with = "glints"
mask = "data/…"
hangs_on = "placement"
why = "dense glints keep their form"
at = [[3240, 2706]]

[[step]]
do = "develop"
settings = { exposure = 0.0 }
measured = { colour_limit = "3fc173fe" } # what the engine measured when this was accepted

[same]
line = { most = 16, of = 65535 }
proof = ["data/…", "data/…"]             # three native crops of the accepted picture

[unsaid]                                 # empty, or the engine calls its picture PARTIAL
look = "finishes/green-scarab-a2/light.py: no home yet"

[owed]
mix = "a trial: no owner has seen it"
```

**Each line is one of four kinds, and says which.**

| Kind | Example | On a new merge of the same stack |
| --- | --- | --- |
| a setting or a rule | a switch, shader text | worked out anew |
| data on the placement | mask, outline | holds; look at it again |
| data on one master | crumb fills, level map | stale: the engine stops, or runs without it on request and says so |
| frozen pixels | the look, as a last resort | stale, always |

**Fingerprints.** One identity, asked by every cache, window and record: the program's hash joined with
the hash of every text in force. This is the review's first request, and rule 52 carried on. The
recipe's
own identity is the hash of `recipe.toml`, which names every other file by hash.

**Marks** are worked out by the engine, never believed from the file: NOT CLEARED, NOT TIMED and
EXPERIMENT from the register of switches; *changed engine* for a patch; *mixed*; *drawn* with its share;
PARTIAL when something is unsaid. They go into the picture's record and its description, as today.

**Running it.** `strehl keep-run FOLDER --stack DIR --out FILE`, a working name. Opening a photograph
still runs no code: it shows kept pixels. A recipe runs when somebody says so.

**What it needs.** Strehl and a graphics card with its driver. Without a card, a recipe that holds text
stops and says so; there is no quiet second way.

**What "the same picture" means.**

1. *Bytes*, with the same program, card, driver, placement and data.
2. *The line written in the recipe*, for anything else. Proposed: at most 16 of 65,535 in the finished
   16-bit picture, and nothing at all outside the pixels a step names.
3. *Proof*: every run compares three kept native crops and prints the largest difference. A newer Strehl
   that draws the animal differently then says so by itself. The warning of today cannot.

## 4. The last step of an investigation

A bench call. `keep` is taken (it names a version), so I propose **`settle`**; the word is free on main.

```python
settle(S, 'green-scarab-glints')
```

1. It writes the folder from the history: each step as a setting, as data or as text. Python that made a
   mask becomes the mask, with the program's hash beside it as its source.
2. It starts the engine alone, with an empty environment and no Python on its path.
3. It holds that picture against Python's by the line, and shows the three worst places at native size.
4. It moves the mask by 8 px and runs once more. That run must fail, or the check is blind.
5. It prints what could not be said, by step, into `[unsaid]`.

**That list is the engine's work list.** A step that turns up in it for a third animal has earned a
place
in the engine (ARGUED). Nothing is ported before that.

## 5. What the engine must gain, smallest first

Sizes are my guesses in lines of Rust without tests (ARGUED), except where a source is named. All are
off
unless a recipe asks, so today's pictures keep their bytes; that has to be shown each time.

| # | Gain | Size | Risk | Unlocks |
| --- | --- | --- | --- | --- |
| 1 | **One file, one command.** Acts on the develop part and its layers, checks the placement, carries measured numbers, compares the proof | 300 to 400 | low: joins what exists | merge, outline, crumbs, frame, and the mix nearly exact |
| 2 | **Mix.** Two masters and a mask give a linear master with its record | 150 to 200 | low | the mix exact, without 75 MB of copied light |
| 3 | **Restoration out and in.** Every render leaves its numbers; a render can take another's | about 200; the window's code exists | low; a wrong donor softens or rings, so only the same stack | both merges of a mix sharpened alike |
| 4 | **Sockets landed**, with the review's three points: one identity; a patch acts or the run stops; a function that replaces nothing is an error | study: about 200, and the three points | middle: the review names six silent failures on a whole render | a changed merge rule without a build |
| 5 | **Picture text.** A shader text after the merge: pictures and maps in, a picture out, the engine's own blurs and bounds | 600 to 900 | middle: memory on a 60-megapixel picture, a lost card | A2's look; the mask's rule |
| 6 | **The rule door on the whole stack**, with its three other functions | not estimated | middle | rules proved in a window |
| 7 | **Desktop**: open, run, show marks | not estimated | rule 51 in full | use without a command line |

**Why text and not modules after the merge.** The study put a WebAssembly door there: 10 to 11 MB, 50 to
61 packages, and *somebody needs a compiler to make each module*. That last point is what the owner's
question wants gone. Text needs none, the engine already checks and compiles text (`strict.rs`,
`rule.rs`), and A2's look consists of sums and blurs. What text does badly is finding things, such as
joined regions and distances, and that stays in Python as data. If a finding step ever has to run in the
engine, the module door is still there to be built.

**Rule 51** (nothing ships untimed). Gains 1 to 6 are commands for one photograph, off by default and
out
of the desktop's reach: they may land untimed, marked. Gain 7, or any default, needs the full timings on
both folds with peak memory.

**Rule 57** (show the gain in a finished picture first).

| Gain | Shown? |
| --- | --- |
| 1 | needs none: it changes no picture |
| 2 | half: the mix is finished at native scale as a trial, and the owner has not seen it |
| 3 | **no**: the two rises differ, but nobody has shown the difference in a finished picture |
| 4 | as a tool it needs none; each rule that comes through it does |
| 5 | yes for A2: the owner chose that finish |

## 6. The prototype

**Question:** can today's Strehl make the glint mix from data, alone? The place was 2,048 px square, out
of masters that exist. Nothing was merged or built. The lines were
[committed before the run](../../experiments/agent-toolbox-6/kept-recipe/pass-lines.md).

All MEASURED, in steps of 65,535, on finished 16-bit pictures:

| Arm | Most under the mask | Px over 16, of 41,954 | Outside the mask |
| --- | --- | --- | --- |
| **From data, as Strehl is** | 103 | 5,006 | up to 113, at 698,633 px |
| **From data, colour limit given** | **36** | **106** | **0** |
| Must fail: no layer | 56,869 | 28,564 | 0 |
| Must fail: layer moved 8 px | 64,332 | 34,266 | up to 47,385 |
| Must fail: light 1 % up | 239 | 22,967 | 0 |

The last three are given with the colour limit. One changed byte, a missing file and a wrong size: each
refused, no picture written.

**Verdict: line 1 (at most 16) FAILED. Line 2 (nothing outside) held once the limit was given.** The
line
was not moved. For scale, 36 is a seventh of one 8-bit step; as 8 bits, 724 px differ, by one step.

**Two findings that change the design:**

1. **The colour limit.** Develop measures the edge of pure colour on the picture *before* its layers. A
   mix laid as a layer therefore shifts colours slightly over the whole picture, unless the number is
   carried. The switch that carries it, `STREHL_COLOUR_LIMIT`, is NOT CLEARED, and today's record of a
   developed picture does not name it: gain 1 has to write it down. With gain 2 the mix is a master of
   its own, and the number comes out right by itself (DERIVED).
2. **The rounding.** A layer keeps 16 bits for each tile between its darkest and brightest light. Beside
   a glint of 12 times white, a dark pixel gets coarse steps. MEASURED after the run, as a diagnosis:
   with
   the light exact and only the mask rounded to 16 bits, the most is **1**. So gain 2 takes the light
   from
   the second master and only the mask from the file.

**Not shown:** a whole picture; a run from the shots by one command; the look; any other animal; another
card. The settings were Strehl's plain ones, not A2.

## 7. What stays in Python, and what porting it all would mean

Python stays wherever somebody is still looking for something: outlines and crumbs, masks by new rules,
measures, sheets for the eye, questions to the owner, drawing. These change daily, and most of them end
as one mask or one number.

Porting it all would mean:

- `scripts/bench`, 24,845 lines (MEASURED), besides every study's and finish's own programs;
- replacements for numpy, OpenCV, SciPy, tifffile and Pillow, matched closely enough that kept results
  still hold;
- a compiler for every new idea, where today a script is saved and run. That undoes the reason for
  replacing shader text at run time.

It would not make pictures faster in any way that counts: the heavy work already runs in the engine
(ARGUED, nothing was timed).

## 8. Plan

Each step ends with its line, and with an input that must fail it. The lines are fixed before the build.

| Step | Work | Passes when | Must fail |
| --- | --- | --- | --- |
| **K1** | Gain 1; `settle` for merge, layers, outline and frame | The green scarab's recipe of 2026-12-24 gives, through the one command, the same bytes as today's `stack --recipe` and `develop` one after the other with the same program: master and finished file. Without a recipe, today's bytes | another placement; one byte of data changed; an unknown step |
| **K2** | Gain 2; `settle` for a mix | From the two whole masters and a 16-bit mask, the developed picture is within 2 of 65,535 of the trial's, and equal outside the mask | the mask moved 8 px; masters of two placements |
| **K3** | Show the restoration's difference at native scale. Only if it is seen: gain 3 | A render that takes its own numbers gives its own bytes; one that takes another's prints that one's rise | numbers from another stack |
| **K4** | Gain 4 | The review's checks: yesterday's patch under the same file name gives a new identity everywhere; a patched run with no card stops; an unused function is an error | each of the six silent failures, planted |
| **K5** | Gain 5; A2's look as text | The whole picture, as 8 bits, is nowhere more than one step from the shelf's. The owner cannot tell them apart | the level map 80 px wide instead of 90 |
| **K6** | Gain 7, after two recipes have been used in earnest | rule 51, whole | |

K1 and K2 need a whole render each for their checks. K5 is the largest. Gain 6 waits for a rule that has
proved itself in a window.

**When to stop:** if after K2 the next two animals leave nothing in `[unsaid]` but the look, K5 is worth
building. If they leave other things, those go first.

## 9. Questions for the owner

| # | Question | Default |
| --- | --- | --- |
| 1 | Build K1 and K2 now? | **yes** |
| 2 | Shader text, rather than plug-in modules, for the steps after the merge? | **yes** |
| 3 | May a recipe hold finished pixels as a last resort, marked and tied to one master? | **yes** |
| 4 | A desktop button now, or later? | **later** |

## 10. Limits of this text

- Two pictures of one animal were taken stock of. Another animal's finish may need other steps.
- A2's look as text is ARGUED from reading its program. No line of it was written. Its largest direct
blur
  is 10 px; the 90 px level arrives as a map.
- That shader text gives the same bytes on another maker's card is UNVERIFIED, so the recipe has a line.
- Nothing was timed.
