# The toolbox: plan of record

**Status:** Plan of record (2026-12-27, main at 1cada7db3)

- **Of the 22 steps agreed on 2026-12-24, twelve are on main in part and ten are not begun.** None is
  proven whole. **None of it is in the Strehl you have installed:** it works from Python, with a Strehl
  built from the newest source.
- **What works that way:** open a place of a stack and merge it again under other switches or a rule;
  lay the shots beside it; see the true picture; send versions to a telephone and keep the answer; lay
  out a plate; search for tools; have two merges judged blind; render a whole stack from a recipe, on
  this PC only when its memory is free; make the green scarab again from its finished merge, no pixel
  different (from its shots: not yet).
- **Built but switched off:** undo, hold and layers. Faults are open; never tried on a real photograph.
- **Missing, and felt most:** the way from a finished merge to a finished picture. Outline, crumbs,
  hairs and mixes are still made by scripts written for one animal.
- **A kept result will be one folder inside its stack:** programs, settings, data, Python versions and
  the Strehl that made it. The pieces exist in part; nothing joins them yet.
- **Next six lanes:** 1. that folder, run by one call; 2. Strehl refuses a recipe it does not
  understand, and one render can use another's sharpening; 3. whole renders that start on this PC by
  themselves (the largest may still need other programs closed); 4. the undo made fit to switch on; 5.
  outline and crumbs as calls for any animal; 6. "take the sharp planes near here".
- **Is it making the work quicker? Not known yet.** Every lane now gives two numbers (part 8). Most
  scripts of the last picture lanes still do not use the toolbox.

**How to read this.** VERIFIED: read in the code or in a record. ARGUED: my judgement. The root's
figures for this PC's memory come from its notes. Three lanes were at work while this was written. A
state below is VERIFIED unless it says otherwise. No test was run for this page. The root ran fifteen of
the Python sets on main on 2026-12-27: all passed, but 35 of P1's 69 tests and 21 of M1's 43 were
skipped, for no Strehl was named to them. `B/` is
[`experiments/agent-toolbox-build/`](../../experiments/agent-toolbox-build/). The design is [round
4](2026-12-agent-toolbox-4.md), section 15; its head still says that only `window` and `fold` are on
main, which is out of date.

## 1 and 2. The plan as agreed, and where each step stands
In the design's order. First what the step is for; then what is on main, and what its own done-line
still wants. I found no step with proof for the whole of its done-line.

### The stack
- **S1. Open a place, merge it again, see why.** ON MAIN IN PART: af040283d, f1eaecf28, b4dc2ff55,
  26857ba2a. Tests: `test-bench`, `-lost`, `-replay`, `-measure`, `-finish`, `-gaps`. Records `B/s1/`;
  reviews `review-a.md`, `review-b.md`, `reviews/window-finish.md` there. There: `window`, `fold`,
  `lost` at one place, `written_by`, `w.why`, `along`, `finish` of a window. Wanting: agreement with the
  whole render for a subject that is no beetle under the haze switch and for a stack of one shot a plane
  (two fills owed); planes, winner and weights of the whole picture; tiles (one tried by hand; no call).
  `w.why` can name a blurred plane where the sharp one is missing from the stack.
- **S2. A merge as a recipe file, a register of switches, one driver.** ON MAIN IN PART: 7607f82b9.
  Record [`experiments/agent-toolbox-3/recipe/`](../../experiments/agent-toolbox-3/recipe/README.md),
  reviews `review.md`, `review-2.md`, `review-3.md` there. Two masters came back from their recipes byte
  for byte. Wanting: the desktop sends no recipe; `[fold]`, `[develop]` and `[[hand]]` are kept as text
  and nothing acts on them; no return shown for a third master or a subject that is no beetle.
- **S3. A rule of one's own beside the haze switch.** ON MAIN IN PART: 28ccfc30c (`bounds`, `placebo`),
  2bae07edf (its clock). Test `test-bench-rule`. Record `B/s3/`, reviews in `s3/reviews/`. The second
  slice, `vote`, is BUILT AND REVIEWED, NOT MERGED (branch `impl/tb-build-s3`, 4f2937f2e); its review
  says to wait for a use. Not built: `share`, `give`, planes or weights handed in. The pits that this
  step was to mend were mended in the engine instead (`STREHL_PYRAMID_PITS=two-reads`, dd940ea14, off by
  default).
- **S4. The same on the whole stack: `inside=`, `mix=`, several passes, `lost(at='grid')`.** NOT BEGUN.
  The help of `fold` says "not yet" for each. Near it: the depth brush; `strehl session` (experimental);
  `replay(inside=)` on a window; `stack([a, b])`, a mix of two passes as one layer, behind P2's setting;
  and `mix` on two masters, which `tb-masters` is writing. A fourth mix must know the other three.
- **S5. A changed engine for one photograph, in the desktop.** NOT BEGUN there. From Python,
  `window(program=)` and `render.fold(program=)` take a Strehl of one's own. A study of replaced
  functions is done and reviewed ([sockets](../../experiments/agent-toolbox-5/sockets.md)); its engine
  code stays on `impl/tb5-sockets`.
- **S6. Restoration and glint layer obey a rule and `inside=`.** NOT BEGUN. Near it: `finish` carries a
  kept window through both.
- **S7. A stack from any arrays.** NOT BEGUN. No code.

### The picture
- **P1. The true look, renders, arrays out, develop as a call, offers, the hunt.** ON MAIN: aca6bda2f.
  Test `test-bench-p1`. Record `B/p1/`, review `p1/review.md`: fit after changes, and later looks
  (ed61bd820) let it merge. Wanting: a second try of the hunt with enlarged views (a fresh agent found 9
  of 24 planted faults), two blind spots of the outline, a timing.
- **P2. History on disk, an undo for each author, layer, keep, hold.** ON MAIN, OFF BY DEFAULT
  (`STREHL_EDIT_HISTORY`): daaa4324c, 476c43d16, af66ab91c, f21a0b319, 070450050, ca5c79a99. Tests
  `test-history`, `test-history-file`. Records `B/p2a/` and `B/p2b/`, five rounds of review in `p2b/`.
  Not fit to switch on for a real photograph: the conditions stand in [round
  4](../../experiments/agent-toolbox-build/p2b/reviews/round-4.md) and at the end of [round
  5](../../experiments/agent-toolbox-build/p2b/reviews/round-5.md). Not built: the return screen; a way
  to shut out a damaged line; one Relief number for the subject (`history-place.rs:280` refuses a cover
  while Relief is on). Tried only on made photographs of 6 million pixels or less.
- **P3. The finishing tools in Develop, one by one; one picture in HDR.** NOT BEGUN. On the shelf stand
  cards for them; only 5 of the 36 tool cards have anything that runs. One finish, the green scarab's,
  runs outside Develop by `remake` (below).
- **P4. `retouch`, parts with joints, the body.** NOT BEGUN. The help says "not built yet" and gives the
  way by hand.
- **P5. `compose`, flat.** ON MAIN: 81362e0e4. Test `test-bench-compose`. Record `B/p5/`, reviews in
  `p5/reviews/`. Wanting: no person has moved and retyped anything on a page yet; no photograph of a
  real scale was measured; no record is written beside a page.
- **P6. `compose`, pulled apart; a layered file.** NOT BEGUN. Sketches only.
- **P7. Films and pages that answer.** NOT BEGUN as a call. The studies make theirs by scripts.

### Between them
- **M0. Help that is tested, a made stack for the examples, the paragraph in `AGENTS.md`.** ON MAIN:
  fa2cf7be6, 2952d2060. Test `test-help`. Record `B/m0/`, review `m0/review.md`. Wanting: the larger
  measure with and without the paragraph; of ten false sentences planted in the help, the tests caught
  one.
- **M1. `peek`, `ask`, offers as a telephone page.** ON MAIN: 927869a08. Test `test-bench-m1`. Record
  `B/m1/`, review `m1/review.md`. Wanting: `peek` on an animal nobody has seen; the page under a real
  thumb and in other browsers.
- **M2a. The shelf: search, use, put.** ON MAIN: 9e47b18d9. Test `test-shelf`. Record `B/m2a/`, review
  `m2a/review.md`. Wanting: neither fresh agent changed a tool that was there and put it back; no
  `strehl shelf` in the engine.
- **M2b. Rows from recipes, `shelf(w)`, both folders joined.** ON MAIN IN PART: 9e47b18d9. `shelf(w)`
  tries every tool on a window, and one's own folder is read with everybody's; tests in `test-shelf`.
  Wanting: a row that writes itself from a recipe.
- **M2c. The door for strangers.** BEGUN: 9e47b18d9, c42d3bf4a. Signatures, trust, refusal of a forged
  line or a private path. Wanting: the three templates, uses counted by people and subjects, the other
  plants, a stranger's try.
- **M5. Studies.** HALF ON MAIN: c42d3bf4a, the half in the repository, 21 kinds. Test `test-studies`.
  Record `B/studies/`, review in `studies/reviews/`. Wanting: the folder beside a photograph and the
  view over all. Twelve later studies (758385d06) were not moved in.
- **M3. Limits kept by the rig, then `ask` reaches it.** NOT BEGUN.
- **M4. By hand: walk, point, brush, the shelf in the desktop.** NOT BEGUN. The depth brush is older.

**Without a step of their own, and not begun:** `again=`, `surfaces=2`, `eye`, a `lens` taken in, an
offer of predicted pictures.

**Dropped:** nothing in the list by anybody's word. Set aside: of the [kept
recipe](2026-12-kept-recipe.md) steps 1, 4 and 5, and step 2 inside the engine, by the owner's decision
of 2026-12-27; and the rest of S3, on its review's advice, until a use asks for it.

### Built from use, beyond the agreed list
All on main, each with a record and a review under `B/` and, but for the first, a test `test-bench-` of
its name: **practice** de0e46498 (five first uses and what they mended); **guards** cbd4af232, 9303ed947
(what cannot be taken back); **gaps** 8165753eb (`drawing`, `price`, `sheet`, `questions`); **whole**
aafd18397 (`window` and `render.fold` wait for turn and memory; one real render has run to its end, no
real fill has); **judge** a32bc8a63 (two merges read blind beside the shots; no person has read a deck);
**remake** 1661ac6c3 (a finish as rows, `finishes/green-scarab-a2`); **arms** 8615a13df (sets of
switches side by side).

**At work, not on main:** `tb-env` (the Python packages pinned, with a proof; under review),
`tb-masters` (`mix`, a first look at a new master, does one master lie on another, pieces of a mask),
`tb-finish2` (the black jewel beetle as a second finish). Lanes 1 to 3 of part 7 have ledger rows since.

### Where the ledger and the code disagree
- Four rows say ALLOCATED and are done: `agent-toolbox-3-recipe-2026-12-24` and
  `agent-toolbox-3-window-2026-12-24` are merged; `quality-fixes-qf-agenttools-2026-12-23` and
  `quality-fixes-qf-review-agenttools-2026-12-23` have their document and review on main.
- The row of `tb-env` says three packages and Python 3.11. Its branch pins thirteen (seven for the bench
  itself) and Python 3.12.
- The shelf's row says its three calls are not handed out by `from bench import *`. They are. The row of
  the finished window says `fold` has no `camera=`. It has. The guards' row says 63 tests; there are 64.
  The kept recipe's row says that four questions are before the owner; they are closed.
- The bench's first screen says "Undo is not built", and five lines above it names undo, keep and layer
  for a photograph with a kept history. The second is right.

## 3. What is left, in order
Sizes are ARGUED: small (some hours), a day of one lane, several lanes.

1. **The recipe that goes with a stack.** Several lanes. The owner's decision; without it each chosen
   picture hangs on scripts. It can begin now. Its proof is a whole render from the shots, so it waits
   for item 3, and for the three lanes at work.
2. **Two changes in the engine.** The refusal of a recipe that Strehl does not understand: small, a
   fault today, may land at once. The restoration written down and taken in: a day, and it merges only
   after a finished picture has shown what it brings (rule 57).
3. **Whole jobs that start on this PC, and the first fill seen to its end.** A day. It blocks every new
   place, every new subject, S1's two owed fills and the proof of item 1. A render with shorter
   exposures asks for 42 GB of room, one that also reads every shot twice (the pit cure) for 48. This PC
   idles at about 38 (the root's measure). No forecast helps the second: it needs other programs closed,
   or a render that takes less.
4. **P2 made fit to switch on.** Several lanes. In the design P3, P4 and M2b's rows wait for it.
5. **The road into the installed Strehl.** Several lanes. S1 and S2 each list debts before a package,
   timings above all (rule 51), and P2 cannot be switched on for the owner before the installed Strehl
   holds its code. Nothing of items 1 to 4 reaches the desktop without it.
6. **Outline, crumbs and cover as calls** (P3 and P4, first in Python). Several lanes. The largest block
   of hand work. As calls on files they need not wait for P2; in Develop they do.
7. **`inside=` on a window, then on the whole stack; `lost(at='grid')`** (S4). Several lanes.
8. **A round of small calls that several lists name** (part 4): the finish of an inset place, colours
   led to a master's and back, a place cut out as a master, `replay` with differences apart. A day or
   two.
9. **Planes, winner and weights of the whole picture** (S1's rest). A day. About 58 GB of disk for 131
   planes, 79 GB for the scarab's 182. Needs 3.
10. **The three cures in one merge** (pits, one exposure, site lift). A day to find out whether it can
    be: `pyramid-pit-floors.rs:564` refuses them together. A change of the engine, so rule 57 holds.
11. **Tries owed on what is on main:** P1's hunt, M0's larger measure, M1 on an unseen animal, P5 by a
    person. Small each.
12. **Shelf cards that run; rows from recipes** (M2b's rest); **studies beside a photograph** (M5's
    rest). A day each, after 4 and 6.
13. **The recipe in the desktop** (S2's rest), then **a changed engine there** (S5). Several lanes.
14. **S3's rest, S6, S7, P6, P7, M4, M3, M2c's rest.** Several lanes each, all still in the plan. S3's
    `vote` is ready and waits for a use. M4's walk needs S1 alone and could begin now; its pointing
    needs P2, its brush S4. M3 waits for a free rig, M2c for somebody outside.

The design's list for one builder has S3, M2b, M5 and M2c before S4. Here S4 comes earlier, because use
names it often, and S3 later, because no fault asks for it now.

## 4. The gaps that use has found
Every list of hand work was gone through item by item: 19 lists, 165 items, counted on main at
4cb728cd0. A call does 46 of them today; for 9 a call was there and was missed; 3 are no gap. **The
other 107 all stand below.** In brackets: how many lists name it, and with how many items. The sorting
is mine. `qf-curefinals` and `qf-refinish` left scripts and no list.

- **A finished picture held against the shots, blind; a window or a shot through a finish.** (5 lists, 8
  items.) New. Partly in `tb-masters`, then lane 6.
- **A true "nearer to the shot", by cell, inside a mask, near glints and away from them.** (5, 5.) New.
  The review of `judge` showed that such a count can call a blur nearer, so it must fail on a blur.
- **Work on whole masters.** (4, 13.) Mix by a mask and judge its pieces; does a master lie on a window
  or on another; a first look at a new one; where two differ most; places by lot. `mix=` is in S4, the
  rest is new. `tb-masters` builds the core.
- **`replay` that can do more.** (4, 11.) The differences between a colour's sites apart, a plane's
  light or noise changed, the evidence behind the weights, a smaller size that waits for a larger. New.
- **Two finished files of one frame compared.** (4, 8.) Ground, steps along a mask's edge, faults that
  one has, at which size it shows. New.
- **Smeared or torn glints found between two merges; `seam` that reads among glints.** (4, 5.) New.
- **The restoration of a render kept, its gain read, handed to another.** (3, 5.) In part S6. Lane 2.
- **The sharp shot at many places of a whole picture.** (3, 4.) In the plan as `lost(at='grid')`, S4.
  Lane 6.
- **From the camera's colours to a master's and back.** (3, 3.) New; `judge` and `drawing` do it inside
  themselves.
- **A place cut out of a master, that `develop` takes as a master.** (3, 3.) New.
- **One queue for builds, renders and a plain develop.** (3, 3.) New; a small driver and no call.
- **Outline with hairs, finders with controls, parts of the animal, a cover for dust.** (2, 5; and the
  finish's map and the scripts of `qf-curefinals`.) In the plan: P3, P4. Lane 5.
- **A layer outside a history; a run with nothing else in reach; a recipe tried on a made stack.** (2,
  6.) New. Lane 1.
- **`finish` of an inset place that cuts for itself, with its numbers at hand.** (2, 2; two more records
  complain of it.) New.
- **"The sharp planes near here": place and radius in, mixed merge out.** (2, 2.) In the plan as
  `inside=`, S4. Lane 6.
- **Grain on dark flat places of a whole master.** (2, 2.) New; `price` has it for a window.
- **Crops of shots and merges with a mask's edge drawn.** (2, 2.) New. **A stand-in whole master for
  tests.** (2, 2.) New.
- **`remake` asks the same thirty questions again on nearly the same merge.** (1, 1.) New.
- **Named by one lane each, 17 items, all new but one:** a film writer (P7); shifts between planes;
  which colour stands at the least of all planes in one spot; a master developed with another's tone; a
  list of stacks taken from another lane; the lock's helper told from other children; a scan of the
  whole for bright and pale places; a look that runs for this animal; sliders tried quickly, and the
  curve read from that; a list of files with sizes and links; depth in pixels of the finished picture;
  where a window lies in it, and its scale; reductions averaged as light; a test bench for pages; a
  window merged without bright rims round glints.

From the root, checked in the code (VERIFIED). None of them is in the plan but the last:

- The memory forecast is a fixed table (`whole.py:14`) and never reads the peaks in `run.json`.
- `BENCH_NEED_GB` sets room and free memory alike (`whole.py:74`).
- No call attends a whole job: waits for a quiet PC, watches, sums up. The root has scripts for it.
- A recipe of a newer format is taken (`recipe-run.rs:99`; part 6).
- Agents miss calls that exist: four in `qf-scarabfine`, two in `qf-glintnet`. That is M0. The arms lane
  brought its 38 trial searches from 23 right to 38, on questions known to its author.

## 5. The move onto the toolbox
Scripts of a lane and its review, counted on 2026-12-27 as files, lines, and files that import the
bench: `qf-scarabglints` (a mix) 95, 2,387, 10; `qf-pitcard` (an engine cure) 54, 2,379, 6;
`qf-lostdrawing` (a diagnosis) 45, 1,713, 4; `qf-scarabfine` (merge arms) 36, 1,162, 5; `qf-curefinals`
(two pictures finished) 33, 1,049, 0; `qf-glintnet` (cause and cure) 28, 739, 13; `qf-pitplanes` (a mix
near floors) 21, 559, 9; `qf-second` (nine whole renders, read blind) 20, 426, 4; `qf-refinish`
(finishes mended) 8, 736, 0.

What is done outside, and what brings it in. A script that a second lane uses is a gap from now on.

- **Finishing a picture.** By scripts, but for the green scarab. `tb-finish2` brings the second; the
  second beetle and the mix of two lights are two rounds more (the finish's map). Then lane 5 below.
- **Mixing and comparing whole masters.** `tb-masters`.
- **Judging a finished picture.** `judge` says that it is no verdict on a finish. Lane 6.
- **Whole renders and fills.** The root starts them, with waiters and a lane's old driver. Lane 3.
- **Probes of the engine** stay scripts, for each is made once; `arms` takes the part that repeats.
  **The PC's upkeep** is no work on a photograph and stays outside.

## 6. The recipe that goes with the stack
One folder, part of the stack's definition. One call reads it and gives the same picture again from the
shots. **It lies in the stack's own capture folder and travels with it** (the owner's decision of
2026-12-27). The toolbox may write that one folder there, by its one call for that and by nothing else.
Every other write, move, rename or delete in a capture folder stays forbidden, and nobody writes there
by hand. The call does not exist. Until it is built and reviewed nobody writes into a capture folder.
Who deletes the stack deletes the recipe with it.

| It must carry | There today | Missing |
| --- | --- | --- |
| Which shots | A fingerprint in the merge's recipe | A compacted capture has another and is refused |
| The switches | `render.fold` with a recipe, and its record | More than one merge in a recipe |
| The placement | `render.fold` keeps the map | It names the capture's folder: never to be committed |
| The mix of merges | `mix`, at work in `tb-masters` | Its mask and record as rows |
| The finish | Rows, programs, kept light; `remake` | It begins at a master, not at the shots |
| The Python | Pins and a proof, on `impl/tb-env` | The merge to main; the wheels themselves kept |
| What runs the folder | The bench: `remake`, `render.fold` | Its commit, and how it is got again |
| The Strehl | Its hash is written down | A copy in the folder, checked at each start |
| The chosen picture | A file elsewhere | A copy or its fingerprint and crops |
| The proof | `remake` compares every pixel | The same for the merges before it |
| Trust | Finishes only from the repository | A rule for one that came with a stack |

**Built as:** the last part of S2 with the finish, and a step of its own because the design has none:
call it **R1**. The owner's settings and hand edits follow with P2, which can write them down.

**What will make it hard to go stale:** it runs its own copies of its programs; versions are pinned;
each file is named by its hash; it proves itself against the chosen picture. The scarab's programs do
not import the bench (VERIFIED), and that must stay a rule. But `remake` and `render.fold` are the
bench, and that changes every day. So the folder says which bench made it, by commit, and how that bench
is got again, and it is proved against that one.

**The Strehl that made it must be kept the day its picture is chosen.** Today nothing does that. The
program of the chosen scarab's merge (`be80bd6730c1`) lay only in a build folder; the root has kept it
since. The recipe files of the other two subjects name the same program, but that their chosen pictures
rest on those merges is not shown, so their programs are not known to be kept. That of the scarab's
merge with the pit cure is lost, and the newest finished scarab leans on that merge. I advise the copy
inside the folder: outside, a stack taken to another PC arrives without it. The search for private names
must then pass over it, for it holds drive paths.

**What does not protect it:** another graphics driver or another Windows may change a value or stop the
old program; shots that were deleted or packed; a package that can no longer be had, unless its wheel is
kept. If the old program does not start, the call says so; it never takes today's in silence.

**A fault to mend at once:** of a recipe in another format `recipe-run.rs:99` only warns, and renders.
The reader of the file keeps such a recipe on purpose (rule 56, `recipe-tests.rs:67`). So the run must
refuse it, not the reader.

## 7. The next six lanes
`tb-env`, `tb-masters` and `tb-finish2` run now and are not among them. Lanes 2 to 4 can start at once.
Lane 1 can start, and ends after lane 3.

1. **`tb-stackrecipe`** (R1, first round). *Builds* the folder of part 6 in the stack, the one call that
   writes it, and the call that runs it from the shots to the finished file. *Rests on* `render.fold`
   and `remake`; on `tb-env` and `mix` once they are on main. *Done when*
   - first, before anything is written: the lane has read in the code what the desktop, the receiver and
     the library's delete, compact and archive each do with a folder in a stack that they do not know,
     and the root has tried the same with the INSTALLED build on a copy. They must leave it alone or
     carry it along (rule 56);
   - "Keep capture corpora read-only" in `AGENTS.md` and its entry in the engineering ledger are amended
     in words, with the owner's decision and its limits;
   - the call refuses to write anything but its own folder, by a test that failed first; and no name of
     a capture's folder stands in a file that could be committed;
   - a folder with any one line of the table in part 6 taken out is refused, and the call says which;
     the call takes its turn first, for a file written while a render reads the stack spoils that render
     (`render.py:363`);
   - the green scarab comes back from its shots with no pixel different, in a fresh Python, in a job
     that the root starts; with one row, the program or one switch changed, the call says which; a newer
     Strehl on the PC changes nothing. The tries run on a made stack or a copy until the review is in.
2. **`tb-engine-recipe`.** *Builds* the refusal, in the run (`recipe-run.rs:99`), of a format or section
   that Strehl does not know; and a whole render that writes its restoration down and takes another's.
   *Rests on* `recipe.rs`, whose reader stays as it is, and on `finish.json`, which a fill writes
   already. *Done when* a recipe of format 1 is refused before a shot is read, and still read and
   written back equal; two merges with one restoration differ only within its reach of where the merges
   do; switched off, the bytes are those of before. The refusal may merge alone. The restoration merges
   only when a finished crop of the mix at native size, one restoration beside two, shows what it does
   (rule 57). If nothing is seen, it is the owner's to say.
3. **`tb-wholejobs2`.** *Builds* a forecast that learns from each run's peak, two names for room and
   free memory, and a call that waits for a quiet PC, watches and sums up. *Rests on* `whole.py` and
   `pace.py`; the root starts the real jobs. *Done when* one real fill ends well with no variable set by
   hand; a planted greedy program still stops it; S1's two owed subjects are held against their whole
   renders; for the render of 48 GB it says beforehand, in one line, that this PC cannot promise it, and
   what would.
4. **`tb-history-on`** (P2, before a trial). *Builds* the mends of conditions 13 and 14 of round 5, the
   rest of R6 to R8, a way to shut out a damaged line, one Relief number for the subject. *Rests on*
   round 5 and its review. *Done when* an independent reader finds met each condition that is code; the
   acts at the owner's desktop (2, 3, 4 and 8 of round 4) are written down for the root; a copy of a
   real photograph of 60 million pixels, made by the root, takes seventy steps, a restart and every
   export; smoothness, time and memory are measured on and off, on a quiet PC.
5. **`tb-outline`** (P3 and P4 begin). *Builds* the outline with hairs, a finder for crumbs, and the
   cover, each with its mark and record. *Rests on* `tb-finish2`, for two finishes show what is common,
   and on the scripts of `qf-refinish`. *Done when* on both finished animals no piece of 60 px or more
   lies over 2 px from the chosen outline, but those it names; on a third, no beetle, with no place
   typed, a fresh reader misses no leg or hair of a list made first; planted crumbs are found and
   planted glints left; nothing outside a cover's mask has changed, and a fresh reader who is not told
   of the covers finds none.
6. **`tb-near`** (S4's first slice, on windows; Python only). *Builds* `fold(inside=)` with "the sharp
   planes near here", beside `fold(planes=)` and `replay(inside=)`; `lost` at many places, beside
   `texture(w, w.whole)`; and the shot beside a finished picture, read blind. *Rests on* kept windows,
   `judge` and `tb-masters`. *Done when* the torn glint of the first uses is mended by one call; hairs
   planted as lost are named, and none on the mended merge; a wrong plane given on purpose reads as
   farther, and the right plane, through the same finish, does not.

Lane 2 alone changes the engine's recipe. Lane 3 alone changes `render.py`; lane 1 only calls it.

## 8. How the toolbox is measured
Since 2026-12-27 every lane hands back two numbers: lines of program written by hand against calls of
the bench used; and the time from its start to the first result that a reviewer can repeat with one
command.

**Where they are kept.** One table in the repository, `experiments/agent-toolbox-build/measure.csv`, a
line a lane: date, lane, kind of work, lines, calls, hours, record. It does not exist yet. The root adds
the line at the merge. A lane without numbers gets an empty cell, never a guess.

**How the owner sees the trend.** Once a week the root sends a sentence for each kind of work with three
lanes or more: lines by hand then and now, hours then and now. Kinds are never mixed. To begin with,
from lists of hand work and not measured alike: about 630 lines in `qf-scarabfine`, 285 in
`qf-glintnet`, over 360 in `qf-pitplanes`, some 200 in `qf-second`.

**What can fool it.** Fewer lines may mean a smaller question, or a gap that nobody named. Hours hold
the wait for the card. So once a month a fresh agent gets a task that was done before, with today's
calls.
