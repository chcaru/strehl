# A kept recipe: the end of an investigation as a file that the engine runs alone

**Status:** Not taken as proposed (decided 2026-12-27)

> **The decision.** A kept result is a Python recipe. It lies in one folder inside its stack, is part
> of the stack's definition and holds everything needed to get the output again. A Python environment
> is an accepted price.
>
> **Of section 5, not built:** step 1 (one file that the engine runs), step 2 in the engine (the
> toolbox mixes in Python), step 4 and step 5. Step 3, the restoration out and in, is wanted by the
> Python recipe too. It is judged by itself, and by rule 57, in the plan of record.
>
> **Why.** A recipe that the engine runs alone leans on that engine. When the engine changes, the
> recipe may stop or differ. That was the risk this text could lower and not take away.
>
> **What stays of use.** The stock of a finish (section 2); the kinds of data and how each is named by
> its hash; the program kept by its hash; the crops that prove a result; the search for private names;
> the notes for the builder (section 11).
>
> **Step 0 (gain 0 of section 5) stands, as a fault to mend:** the engine must not run a recipe that it
> does not understand. Today `recipe-run.rs` only warns of another format, and renders. Its reader
> keeps such a recipe on purpose (rule 56), so the refusal belongs in the run.
>
> The four questions below are closed. What is built instead stands in the [plan of
> record](2026-12-agent-toolbox-plan.md), part 6.

## Summary

- **Can the toolbox end in something Strehl runs by itself, with no Python and no compiler to install?
  Yes, in steps.** It would be a folder, a *kept recipe*: settings, masks, other data, and where needed
  a short shader text. Today Strehl merges from a recipe and lays kept pixels; nothing joins them yet.
- **The trial** was one place of the green scarab's glint mix. It began from two finished merges; no
  shot was read. Strehl alone made the picture from one data file. I saw no difference, but it **failed
  my own line**: 36 off at the worst, 16 allowed (an 8-bit step is 257). Near your chosen look the miss
  is 138. In the plain look, three layers instead of one meet the line, with Strehl as it is.
- **What Strehl should gain, in order:** 1. one file, one command; 2. mixing two merges by a mask; 3.
  sharing one merge's sharpening; 4. replaced merge functions; 5. shader text for the look (not tried).
- **What you get when.** Step 1 alone gives one command for a merge with its outline, filled crumbs and
  black frame, in Strehl's plain look. With 1 and 2 the mix has that look too. Until 5, your chosen look
  can only be stored as a finished picture of the whole animal, which no better merge improves.
- **What it costs.** Recipes with shader text need a graphics card. When Strehl changes, a recipe may
  stop or differ slightly; keeping the old program is the best guard, not a promise.
- **Python stays** for finding, measuring and asking you. Moving it all into Strehl means some 18,000
  lines of code, five libraries, and a compiler for each new idea. I advise against it.

**Four questions, one word each** (my answer in brackets):

1. Build step 1 now? (yes) Step 2 waits until you have judged the mix in the finished trial picture.
2. May a recipe need a graphics card? (yes)
3. Keep each old program that a recipe was made with, once, 38 MB each? (yes)
4. Recipes private, or public in the repository? (private)

---

Labels: MEASURED (run here), VERIFIED (read in code or record), DERIVED, ARGUED, UNVERIFIED. The
prototype: [record](../../experiments/agent-toolbox-6/kept-recipe/README.md). It builds on [toolbox
4](2026-12-agent-toolbox-4.md), the [recipe's first
stage](../../experiments/agent-toolbox-3/recipe/README.md) and the [sockets
study](../../experiments/agent-toolbox-5/sockets.md) with its
[review](../../experiments/agent-toolbox-5/review-sockets.md). An independent reader ran the prototype
again and tested the form; "the reader" below is that review, and its runs are labelled as its own.

## 1. What there is today

VERIFIED on main `8ee51d3b3`, by reading:

| Part | What it does | What it does not do |
| --- | --- | --- |
| `strehl stack DIR --recipe FILE` | Refuses another stack. Sets the merge's switches and options. Writes marks and debts beside the picture | `[develop]`, `[fold]` and `[[hand]]` are kept as text; nobody acts on them. Another program or placement is only a warning. **A recipe with a higher format number is accepted: its unknown sections get a line in the log and do nothing, exit 0** |
| `strehl develop --recipe SETTINGS --layers DIR` | Lays up to 64 kept layers, light and mask, before or after the curve. Refuses a changed, missing or wrong-sized file. Carries marks on | Writes no linear master. Is a second command with a second file. Lays data made for one merge on any other of the same size, without a word |
| Plate, in Develop | A frame past the photograph's edge, in black; quarter turns | Is read from a side file, only with `--side-files` |
| `strehl window --rule TEXT` | Runs a checked shader function inside a kept window | Windows only; one function, `bounds`, of the four designed |
| `finish.json` beside a kept window | Holds a whole render's restoration, and a window can take it | A whole render can neither leave one by itself nor take one |
| Branch `impl/tb5-sockets` | Any function of the merge's shader replaced by name, from text | Not merged. Its review asks three things first |

So there are two static halves, a merge recipe and a develop recipe, with nothing that joins them.

## 2. Stock

Routes: **today**; **data** (made once, the engine applies it); **text** (shader text, no build; the
sockets study MEASURED about a second to compile a merge function); **build** (new Rust, once, for
everybody).

### The green scarab's chosen finish, A2

| Step | Now | Route | Hangs on |
| --- | --- | --- | --- |
| Three merge switches, placement | static | **today** | the stack |
| Stand upright, 400 px black frame | Python | **today**: Plate | the frame |
| Outline: matte, rim, four hairs, held to the chosen one | Python finds it | **data**: one mask. A black layer after the curve lays it today. The look also reads it inside its blurs, so gain 5 needs it as a map | the placement |
| Ten crumbs found, 15 places left alone, ten fills | Python finds and draws | **data**: a layer before the curve; 0.14 % drawn | this master |
| Level map, 90 px wide, one value per 8 px | Python | **data**, about 3.8 MB (DERIVED); nothing in the engine reads it yet | this master, and the outline before the hairs |
| The look: light parted by size, one curve, colour eased, gleam, relief | Python | **text**: sums at each pixel and blurs of 1 to 10 px. Develop's own tone cannot say it | nothing: it is a rule |
| Files: 16-bit TIFF, JPG, small JPG | Python | **today**, but the JPG's noise in the last half step differs | |

Only the look has no home. Until it has one, its result can be frozen as a layer after the curve. **That
layer is the whole animal:** 18.2 million px, 30 % of the frame, and the rest is black (MEASURED by the
reader). Of the finish's nine rows the engine would then work out one, the turn and frame. The merge
beneath no longer matters: the reader laid one frozen look on two different masters, and 0 of 12,582,912
values differed. Crumb fills and level map have no effect either. So it is a picture, not a recipe, and
must be called one. With gain 5 it becomes a recipe, with 0.14 % drawn.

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
of these two masters, so the mask is to be looked at again (ARGUED). It covers 1.56 % of the picture,
5.0 % of the animal (MEASURED by the reader).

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

**The number stays `format = 0`.** It is today's `--recipe` format with new sections. Today's Strehl
refuses an unknown section in a format 0 recipe by name, and that is what makes an older program stop.
Under `format = 1` it logs what it did not understand, says that the recipe may run, sets no switch, and
exits 0 (both MEASURED by the reader). So the number may only rise after gain 0 (section 5) has been in
every program that is still in use. A recipe of one merge and nothing new stays readable by today's
program.

A shortened example, to show the form; it was not run. `…` stands for the rest of a hash or a name:

```toml
format = 0
needs = ["render", "mix", "develop"]     # an engine that lacks one stops and names it

[stack]
label = "green scarab"
files = "7b34a63a…"                      # another stack: stop
placement_file = "data/…"                # the map, without its name line; another map: stop

[engine]
program = "5ab563decc18…"                # another program: see "When Strehl changes"

[[render]]
name = "skin"
glint_ring = "layer"
haze = "relative-contrast"
strikes = "reject"
pits = "two-reads"
STREHL_GLINT_LAYER_CONSERVE = "3"
master = "b0a11048…"                     # the merge this recipe was accepted with

[[render]]
name = "glints"
glint_ring = "layer"
haze = "relative-contrast"
strikes = "reject"
STREHL_PYRAMID_ONE_EXPOSURE = "on"       # has no short word yet
STREHL_SITE_LIFT_DETAIL = "whole"
STREHL_GLINT_LAYER_CONSERVE = "3"
master = "5841a434…"
restoration = "skin"                     # needs gain 3
patch = { file = "text/…", sha256 = "…", replaces = ["…"], over = "…" }     # needs gain 4

[[step]]
do = "mix"
over = "skin"
with = "glints"
mask = "data/…"
hangs_on = "placement"
made_on = ["b0a11048…", "5841a434…"]     # the merges that the rule read
why = "dense glints keep their form"
at = [[3240, 2706]]

[[step]]
do = "develop"
settings = { exposure = 0.0 }
measured = { colour_limit = "3fc173fe" } # what the engine measured when this was accepted

[same]
line = { most = 16, of = 65535 }         # in the look the recipe ends in
proof = [{ file = "data/…", at = [3240, 2706], size = 400 }]  # native crops, accepted

[unsaid]                                 # empty, or the engine calls its picture PARTIAL
look = "finishes/green-scarab-a2/light.py: no home yet"

[owed]
mix = "a trial: its owner has not judged it"
```

**Each line is one of four kinds, and says which.**

| Kind | Example | On another merge of the same stack |
| --- | --- | --- |
| a setting or a rule | a switch, shader text | worked out anew |
| data on the placement | mask, outline | used; marked *look again* |
| data on one merge | crumb fills, level map | **stop**; left out on request, and then PARTIAL |
| frozen pixels | the look, as a last resort | **stop**: it would hide the new merge |

**Every step with data names its merge** (`made_on`), whichever kind it is, and the engine compares it
with the master it has just made. Today a layer made on one merge is laid on another, exit 0, without a
word (MEASURED by the reader).

**Fingerprints.** One identity, asked by every cache, window and record: the program's hash joined with
the hash of every text in force. This is the review's first request, and rule 52 carried on. The
recipe's own identity is the hash of `recipe.toml`, which names every other file by hash. The accepted
picture's record holds it, so a recipe that was edited afterwards is marked *edited*.

**Marks** are worked out by the engine, never believed from the file: NOT CLEARED, NOT TIMED and
EXPERIMENT from the register of switches; *changed engine* for a patch; *mixed*; *drawn* with its share;
PARTIAL when something is unsaid; *frozen* with its share; *look again*, *edited*, *other program* and
*differs*, as below. They go into the picture's record and its description, as today.

**Running it.** `strehl keep-run FOLDER --stack DIR --out FILE`, a working name. Opening a photograph
still runs no code: it shows kept pixels. A recipe runs when somebody says so.

**What it needs.** Without shader text: Strehl alone, as today. With shader text: a graphics card too,
or the recipe stops and says so; there is no quiet second way. Develop runs on the processor today, so
for the look this is a new demand.

**Private, and how that is checked.** The placement map holds the capture's folder name in one line
(VERIFIED in `warpmap.rs`), and this repository is public. My default: **recipes are private.** A kept
folder lies with the photograph's own files, never in the repository. For the case that one is copied
all the same, `settle` does two things:

1. It leaves the name line out of the map, and hashes the map without it. Today's recipes hash the whole
   map; gain 1 reads both. The engine puts the name of the folder in use back when it runs.
2. It searches every file of the folder, data and picture descriptions too, for the capture's folder
   name, the names of the folders above it, and any drive path. One hit, and nothing is written; it says
   in which file, and does not print the name.

**What "the same picture" means.**

1. *Bytes*, with the same program, card, driver, placement and data.
2. *The line in the recipe*, when `settle` holds the engine's picture against Python's: so many steps of
   65,535 at the most, and nothing outside the pixels a step names. The line is read **in the look that
   the recipe ends in**, for a look that lifts the dark enlarges every miss (section 6). For a plain
   look I propose 16; for A2, one 8-bit step.
3. *The proof*, for another program. "Nothing outside" cannot be asked there, since a new Strehl may
   move any pixel. The kept crops are compared, by the same number. Where the accepted picture is still
   there, the whole of it is compared, for three crops of 400 px are only 0.8 % of a picture (DERIVED).

**When Strehl changes.** A different program is only a warning today. The form does this:

| What changed | What happens |
| --- | --- |
| Anything: another program hash | If the old program is kept, it runs that one, unless told otherwise. If not, the new one runs, under a new file name, marked *other program* |
| The new program's merge differs by a single byte | Data on the placement is used, marked *look again*. Crumb fills, level map and frozen pixels **stop**: only the old program can still run that recipe as it was |
| A switch was renamed or settled | Stop, by name. A person mends the recipe |
| A function that a text replaces is no longer the one it was written for (`over`) | Stop. The text is never laid on another function |
| The capture was compacted | It has another identity, so today the recipe refuses its own photograph. A person adds the new identity, after the proof has held |

**A failed proof** does not delete anything and does not pass either. The picture is written under a new
name and marked *differs*, with the largest difference and its place. The command ends with an error.
The accepted picture stays the photograph's picture until its person says otherwise. If the proof holds,
*other program* stays in the record and nothing else happens.

**Keeping the old program.** The old program lies outside the recipe folders, once, named by its hash,
and is not searched. That costs 38 MB for each version. The pit cure shows the need: the program that
made its master is gone, and today's gives it nearly, not to the bit (the reader, from its record). It
does not keep the card's driver, so even then bytes are not promised. A program kept this way never goes
public: the RAW decoder's licence forbids handing it out alone.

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
5. It searches the folder for names that must not leave this PC (section 3).
6. It prints what could not be said, by step, into `[unsaid]`.

**That list is the engine's work list.** A step that turns up in it for a third animal has earned a
place in the engine (ARGUED). Nothing is ported before that.

## 5. What the engine must gain, smallest first

Sizes are my guesses in lines of Rust without tests (ARGUED), except where a source is named. All are
off unless a recipe asks, so today's pictures keep their bytes; that has to be shown each time.

| # | Gain | Size | Risk | Unlocks |
| --- | --- | --- | --- | --- |
| 0 | **Stop at what is not understood.** A recipe of another format with a section this program does not know stops by name; so does a layer made on another merge, once it names one. Format 0 keeps its strict reading | under 50 | low | every later form |
| 1 | **One file, one command.** A process for each render, the develop part, its layers and side files, `needs`, measured numbers, the record, the proof | 600 to 800; my first guess was half that | middle | merge, outline, crumbs, frame, and the mix nearly exact |
| 2 | **Mix.** Two masters and a mask give a linear master with its record | 150 to 200 | low | the mix exact, without 75 MB of copied light |
| 3 | **Restoration out and in.** Every render leaves its numbers; a render can take another's | about 200; the window's code exists | low; a wrong donor softens or rings, so only the same stack | both merges of a mix sharpened alike |
| 4 | **Sockets landed**, with the review's three points: one identity; a patch acts or the run stops; a function that replaces nothing is an error | study: about 200, and the three points; main has gained a strict compiler since | middle: the review names six silent failures on a whole render | a changed merge rule without a build |
| 5 | **Picture text.** A shader text after the merge: pictures and maps in, a picture out, the engine's own blurs and bounds | 900 or more: the rule door is 1,371 lines for one function | middle: a lost card. Memory is no wall, it can work in strips | A2's look; the mask's rule |
| 6 | **The rule door on the whole stack**, with its three other functions | not estimated | middle | rules proved in a window |
| 7 | **Desktop**: first of all, write marks beside an export; then open and run | not estimated | rule 51 in full | use without a command line |

**Why gain 1 is larger than it looks.** The two switches that tell the mix's renders apart are read once
and kept for the life of a process (VERIFIED by the reader), so one command has to start one process for
each render. Today's half of the work is 1,268 lines without tests.

**The desktop's marks.** It refuses to export a marked master today, and all three recipes in the
repository carry debts. So its first need is to write and show every mark named in section 3. I leave
the desktop for later, after two recipes have been used in earnest.

**Why text and not modules after the merge: my choice.** The study put a WebAssembly door there: 10 to
11 MB, 50 to 61 packages, and *somebody needs a compiler to make each module*. That last point is what
the owner's question wants gone. Text needs none, the engine already checks and compiles text
(`strict.rs`, `rule.rs`), and A2's look consists of sums and blurs. What text does badly is finding
things, such as joined regions and distances, and that stays in Python as data. If a finding step ever
has to run in the engine, the module door is still there to be built.

It costs three things: a graphics card for the look; no processor run to check a text against; no
promise yet for another maker's card. Four of A2's nine rows find things, and they stay data.

**Rule 51** (nothing ships untimed). Gains 1 to 6 are commands for one photograph, off by default and
out of the desktop's reach: they may land untimed, marked. Gain 7, or any default, needs the full
timings on both folds with peak memory.

**Rule 57** (show the gain in a finished picture first).

| Gain | Shown? |
| --- | --- |
| 1 | needs none: it changes no picture |
| 2 | **not yet**: the finished trial picture is with the owner, and he has not judged it. K2 waits for that |
| 3 | **no**: the two rises differ, but nobody has shown the difference in a finished picture |
| 4 | as a tool it needs none; each rule that comes through it does |
| 5 | yes for A2: the owner chose that finish |

**Finished pixels as a last resort: my choice too.** Small places, yes. A whole look, only as a stopgap
until gain 5, marked *frozen* with its share, and called a picture.

## 6. The prototype

**Question:** can today's Strehl make the glint mix from data, alone? The place was 2,048 px square, out
of masters that exist. Nothing was merged or built. The lines were [committed before the
run](../../experiments/agent-toolbox-6/kept-recipe/pass-lines.md).

All MEASURED, in steps of 65,535, on finished 16-bit pictures:

| Arm | Most under the mask | Px over 16, of 41,954 | Outside the mask |
| --- | --- | --- | --- |
| **From data, as Strehl is** | 103 | 5,006 | up to 113, at 698,633 px |
| **From data, colour limit given** | **36** | **106** | **0** |
| Must fail: no layer | 56,869 | 28,564 | 0 |
| Must fail: layer moved 8 px | 64,332 | 34,266 | up to 47,385 |
| Must fail: light 1 % up | 239 | 22,967 | 0 |

The last three have the colour limit. A changed byte, a missing file, a wrong size: refused, no picture.

**Verdict: line 1 (at most 16) FAILED. Line 2 (nothing outside) held once the limit was given.** The
line was not moved. For scale, 36 is a seventh of one 8-bit step; as 8 bits, 724 px differ, by one step.

**Two findings that change the design:**

1. **The colour limit.** Develop measures the edge of pure colour on the picture *before* its layers. A
   mix laid as a layer therefore shifts colours slightly over the whole picture, unless the number is
   carried. The switch for it, `STREHL_COLOUR_LIMIT`, is NOT CLEARED. A developed picture's record names
   it as a debt if its master has a record, and not otherwise, as here (MEASURED by the reader). With
   gain 2 the mix is a master of its own, and the number comes out right by itself (DERIVED).
2. **The rounding.** A layer keeps 16 bits for each tile between its darkest and brightest light. Beside
   a glint of 12 times white, a dark pixel gets coarse steps. MEASURED after the run, as a diagnosis:
   with the light exact and only the mask rounded to 16 bits, the most is **1**.

**What meets the line, and where it is worse.** MEASURED by the reader, after the failure, so it shows
the cause and does not undo the verdict:

| The same light, as | Look | Most | Px over 16 |
| --- | --- | --- | --- |
| one layer, as tried | plain | 36 | 106 |
| two layers, sorted by brightness | plain | 18 | 3 |
| **three layers** | plain | **15** | **0** |
| one layer | near A2, on this cut | **138** | 4,689 |

So exactness is no longer the reason for gain 2. The reason is that a mask lasts and copied light does
not: by section 3 the prototype's own file is frozen pixels, for it holds the light of the second merge.

**Not shown:** a whole picture; a run from the shots (the trial began from two finished merges, and no
shot was read); the look itself; any other animal; another card.

## 7. What stays in Python, and what porting it all would mean

Python stays wherever somebody is still looking for something: outlines, crumbs, masks, measures, sheets
for the eye, questions to the owner. Most of it ends as one mask or one number. Porting it all would
mean:

- `scripts/bench`: 24,845 lines, of which 17,890 are code (MEASURED by the reader), besides every
  study's and finish's own programs. A2's own are 605;
- replacements for numpy, OpenCV, SciPy, tifffile and Pillow, matched closely enough that kept results
  still hold;
- a compiler for every new idea, where today a script is saved and run. That undoes the reason for
  replacing shader text at run time.

It would hardly make pictures faster: the heavy work already runs in the engine (ARGUED, not timed).

## 8. Plan

Each step ends with its line, and with an input that must fail it. The lines are fixed before the build.

| Step | Work | Passes when | Must fail |
| --- | --- | --- | --- |
| **K1** | Gains 0 and 1; `settle` for merge, layers, outline and frame | The green scarab's recipe of 2026-12-24 gives, through the one command, the same bytes as today's `stack --recipe` and `develop` one after the other with the same program: master and finished file. Without a recipe, today's bytes | another placement; one byte of data changed; an unknown step; a format 1 recipe; data made on another merge; a folder name planted in a data file |
| **K2**, once the owner has judged the mix | Gain 2; `settle` for a mix | Both merges are made anew with one program, for the pit cure's old master has no record that names its placement. The engine's mix, developed, is within 2 of 65,535 of Python's mix of the same two, and equal outside the mask | the mask moved 8 px; masters of two placements |
| **K3** | Show the restoration's difference at native scale. Only if it is seen: gain 3 | A render that takes its own numbers gives its own bytes; one that takes another's prints that one's rise. The mix is then looked at again, for it is not the trial's picture | numbers from another stack |
| **K4** | Gain 4 | The review's checks: yesterday's patch under the same file name gives a new identity everywhere; a patched run with no card stops; an unused function is an error | each of the six silent failures, planted |
| **K5** | Gain 5; A2's look as text | The whole picture, as 8 bits, is nowhere more than one step from the shelf's. The owner cannot tell them apart | the level map 80 px wide instead of 90 |
| **K6** | Gain 7, after two recipes have been used in earnest | rule 51, whole | |

K1 needs one whole render for its checks, K2 two. K5 is the largest. Gain 6 waits for a rule that has
proved itself in a window.

**When to stop:** if after K2 the next two animals leave only the look in `[unsaid]`, K5 is worth
building. If they leave other things, those go first.

## 9. Questions for the owner

| # | Question | Default | Why it is the owner's |
| --- | --- | --- | --- |
| 1 | Build step 1 now? | **yes** | It decides what is worked on next. It includes gain 0 |
| 2 | May a recipe need a graphics card? | **yes** | The look as text needs one; Develop does not today |
| 3 | Keep each old program that a recipe was made with, once? | **yes** | 38 MB for each version, against a picture that may drift |
| 4 | Recipes private or public? | **private** | They hold crops, outlines and the placement |

Shader text, frozen pixels and the desktop's turn are my choices, stated in section 5.

## 10. Limits of this text

- Two pictures of one animal were taken stock of. Another animal's finish may need other steps.
- A2's look as text is ARGUED from reading its program. No line of it was written. Its largest direct
  blur is 10 px; the 90 px level arrives as a map.
- Whether shader text gives the same bytes on another maker's card is UNVERIFIED.
- Nothing was timed.

## 11. Notes for the builder

Three smaller points stand in section G of the independent review (`review-kept-recipe.md`). Read them
before building:

- gain 0: what a higher format number does to switches under the old `[merge]`;
- gain 1: how a layer names its merge without an older Strehl refusing the photograph's edits (rule 56);
- the kept program: what is checked before a recipe may start it.
