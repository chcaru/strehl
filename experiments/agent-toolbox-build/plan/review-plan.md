# Review of the toolbox's plan of record

Read: `docs/proposals/2026-12-agent-toolbox-plan.md` and the note at the head of
`docs/proposals/2026-12-kept-recipe.md`, at 2821e1f69. The reader wrote neither. No build, fold, render
or fill. No suite was run. VERIFIED means read in the code, a test or a record. MEASURED means a command
was run, and it is named. Places are given as they stand at 2821e1f69.

## Verdict

**NOT YET.** The page is honest and most of it holds. Every mend is to its text. Six come first:

1. **M2b is called "not begun" and two of its three parts are on main with tests.** They would be built
   twice. M2c is begun too. So the count is twelve in part and ten not begun.
2. **`w.why` is called wrong at smooth places. That was mended before it merged.**
3. **Lane 1 cannot end without lane 3**, and the page says that lanes 1 to 4 can all start and that only
   the three lanes at work hold lane 1 back.
4. **Lane 2's second half stands against rule 57**, and the note at the head of the kept recipe says
   that the same thing is not built.
5. **Lane 2's first half breaks a test that is there on purpose** (rule 56). It must be mended in the
   run and not in the reader of the file.
6. **The largest render asks for 48 GB, not 42.** Its own peak was 39.8 GB, more than this PC has to
   promise when idle. Lane 3's done-line can be met and that render still never starts.

Work that need not wait for the mends: lane 1's reading of what the desktop does with an unknown folder;
lane 2's refusal; lane 3.

One thing to do today, by the root: see "The program that made the chosen scarab" under point 7.

## 1. What the first 20 lines tell the owner

Written before the rest was read. He is told:

- 22 steps were agreed. Ten are there in whole or in part, twelve are not begun.
- From Python he can open a place and merge it again, lay shots beside it, see the true picture, send
  versions to a telephone, lay out a plate, search tools, render a stack from a recipe, have two merges
  judged blind, and make the green scarab again exactly.
- Undo, hold and layers are built and switched off, with faults, and untried on a real photograph.
- The largest lack is the way from a merge to a finished picture.
- A kept result will be one folder in its stack. The pieces exist and nothing joins them.
- Six lanes come next.

What he cannot tell from these lines, and should:

- that **none of this is in the Strehl he has installed**. Candidate 26 was installed on 2026-12-23
  (ledger, row `quality-fixes-qf-c26`), before the first toolbox merge of 2026-12-24. VERIFIED;
- that no step is proven whole. The page says so only in part 2;
- that the scarab is made again **from its finished merge**, not from its shots. The kept-recipe review
  asked for the same sentence once already;
- that a whole render does not start on this PC by itself today.

"Is it making the work quicker? Not known yet" is right and well put.

## 2. State by evidence

All 33 commits on the page exist. 32 are in the history of 2821e1f69; the one said to be unmerged
(4f2937f2e) is not. No link of the page is dead. MEASURED (`git merge-base --is-ancestor` for each).

| Step | The page | What the code, tests and reviews show | Holds? |
| --- | --- | --- | --- |
| S1 | in part | The calls are there. Two fills owed: `s1/round-b.md`, "The row's test". **`w.why`: false, see below. Tiles: more than a design** | in part |
| S2 | in part | `recipe.rs`, `switches.toml` with a `stage` for each switch; two masters back byte for byte (`recipe/README.md`, checks 2 and 4; `review.md`, 2 and 3). `[fold]`, `[develop]`, `[[hand]]` only read as text | yes |
| S3 | in part, `vote` unmerged | `fold(rule=, fields=, placebo=)` on main. `review-s3-slice-2.md`: "WAIT FOR A USE". Ten commits not on main | yes |
| S4 | not begun | The pages of `fold` and `lost` list `inside=`, `mix=`, `at='grid'` as not built. **Two near things are not named, see below** | yes |
| S5 | not begun in the desktop | `render.fold(program=)`, `window(program=)` exist | yes |
| P1 | on main | `review.md`: fit after changes, then fit to merge. 69 tests, 35 held back with no program named (MEASURED). Blind spots and timing owed: `p1/README.md`, "Owed" | yes |
| P2 | on, off by default | Conditions in rounds 4 and 5 as said. `history-place.rs:280` as said | yes |
| P4 | not begun | `bench retouch` says NOT BUILT. `field(joints=)` keeps joints that nothing uses | yes |
| P5 | on main | `third-read.md`: may merge. No person has tried the page | yes |
| M0 | on main | `m0/review.md`; one of ten planted sentences caught (ledger) | yes |
| M1 | on main | 43 tests, 21 held back with no program named (MEASURED) | yes |
| M2a | on main | 36 cards, five with a file (MEASURED). Of those three are programs, one a switch list, one advice to read | yes |
| **M2b** | **not begun** | **Two of three parts are built and tested, see below** | **NO** |
| **M2c** | **not begun** | **Begun; the ledger's row for the studies says so too** | **NO** |
| M5 | half on main | 21 kinds, `test-studies` 55 tests, `studies/reviews/` | yes |

**M2b, "rows from recipes, `shelf(w)`, both folders joined".** VERIFIED:

- `shelf(w)` is there: `scripts/bench/shelf.py`, `_try`, line 1614. It folds a window under every recipe
  tool, or runs every loose tool on a picture, and draws one sheet. Tests:
  `test_try_the_recipes_on_a_window`, `test_try_every_tool_on_a_picture_and_name_what_could_not_run`.
- The two folders are joined and one's own is read first: `_things`, line 785. Tests:
  `test_your_own_is_read_first`, `test_a_use_is_a_row_in_your_own_folder_and_is_joined_to_the_card`.
- Missing: a row that writes itself from a recipe. That alone is left.

**M2c.** On main: code runs only when somebody has read it and signed; a stranger's study waits for a
word, and his next text waits again; a card that forges a line of the index or holds a private path is
refused; a harm is counted by voice. Four of the six plants of its done-line are near a test. Missing:
the three templates, uses counted by people and subjects, the plants for a program that reads a file or
calls the network, and a stranger's try.

**S1, `w.why`.** The page: "wrong at 8 of 9 smooth places in the review". That was the first look. In
the same review (`review-a.md:124`): "smooth skin names no plane at 9 of 9 pixels". The record: 0 of 65
places (`s1/README.md:134`). What stays open is another thing: with the sharp plane taken out of the
stack it still named a plane at 33 of 65.

**S1, tiles.** "Design only". One tile was cut in Python and folded: at most 0.001 DN from its window,
0.004 under the haze switch, on one small place (`round-b.md`, "A tile equals its window"). There is no
call.

**S4, near things not named.** `replay(w, inside=mask)` works on a window. `stack([a, b])` makes a mix
of two passes as one layer (P2, round 5, on main, behind the setting; ledger row `p2b`). `tb-masters`
is writing a `mix`. Three mixes should not be made in ignorance of each other.

**"No step whose whole done-line is proven": right.** For each of the twelve something in the design's
own line is missing. **"Ten and twelve": wrong.** It is twelve in part, ten not begun: S4, S5, S6, S7,
P3, P4, P6, P7, M3, M4.

**Not on the page at all.** The design has "five things that have no step of their own" (section 15):
`again=`, `surfaces=2`, `eye`, a `lens` taken in, and an offer of predicted pictures. None is built in
that sense (MEASURED by search in `scripts/bench`). The page exists so that nothing agreed is forgotten.
They need one line.

## 3. Where the ledger and the code disagree

Each line of the page checked:

| Line | Right? |
| --- | --- |
| Three rows say ALLOCATED | yes. **A fourth does too:** `quality-fixes-qf-review-agenttools-2026-12-23`; its review is on main |
| `tb-env`: 13 packages, 7 for the bench, Python 3.12 | yes, at 28c93e25c, not yet merged. The branch's own `README.md` says the same |
| Shelf's three calls are handed out | yes: `__all__` in `scripts/bench/__init__.py`. The row was true on its day |
| `fold` has `camera=` | yes: `__init__.py:813`. It came with the gaps lane |
| Guards: 63 against 64 tests | yes, 64 (MEASURED) |
| First screen: undo | yes: lines 40 and 45 of the screen (MEASURED). No matter of the ledger |

Ledger text, ready to use (last cell of each row):

- `agent-toolbox-3-recipe-2026-12-24`: "MERGED on 2026-12-24 as build step S2 (main 7607f82b9; its state
  stands in the row `agent-toolbox-build-s2-2026-12-24`). Two of the three recipes were tried and gave
  their masters back byte for byte. Record and three reviews in `experiments/agent-toolbox-3/recipe/`."
- `agent-toolbox-3-window-2026-12-24`: "MERGED on 2026-12-24 as the first part of build step S1 (main
  af040283d; its state stands in the row `agent-toolbox-build-s1-2026-12-24`). Record
  `experiments/agent-toolbox-3/window/`."
- `quality-fixes-qf-agenttools-2026-12-23`: "DONE on 2026-12-23:
  `docs/proposals/2026-12-agent-toolbox.md`, reviewed once, its changes made. Replaced by the later rounds; the accepted design is
  `docs/proposals/2026-12-agent-toolbox-4.md`."
- `quality-fixes-qf-review-agenttools-2026-12-23`: "DONE on 2026-12-23 in two looks and merged (main
  da7082470): `experiments/quality-fixes-2026-12-18/reviews/qf-agenttools.md`."
- `agent-toolbox-env-2026-12-27`, at its merge: "The row's own figures were too low: the bench itself
  needs seven packages and Python 3.12; six more serve other programs and tests, thirteen in all."
- `agent-toolbox-build-m2a-2026-12-24`, add: "Since then the three calls are exported from
  `scripts/bench/__init__.py`. `shelf(w)` and one's own folder read together with everybody's are on main
  with tests; of step M2b only the rows from recipes are left."
- `agent-toolbox-build-window-finish-2026-12-25`, in place of "the bench's `fold` has no `camera=` for
  the older windows": "`fold` has `camera=` since `agent-toolbox-gaps-2026-12-26`."
- `agent-toolbox-build-guards-2026-12-25`: "63 tests" becomes "64 tests".

For the first screen, line 45, at the same length: "Undo wants a kept history: else write new files,
never over old ones." The rest of the line stays.

## 4. What is left, in order

The order is sound in the large: the owner's decision first, then faults, then P2 and the finish. These
things are wrong or missing about what blocks what:

1. **Item 1 needs item 3.** Its proof is the green scarab from its shots. That is a whole render, more
   than one for a mix. Today it starts only with the reserve lowered by hand. The page: "Only its last
   part waits for the three lanes at work." It waits for whole jobs too, and for the root to start them.
2. **Item 3 is understated.** `whole.py:15`: a stack with shorter exposures and every shot read twice
   (the pit cure) asks 40 + 8 = 48 GB. The record's own peak is 39.8 GB. The page's 42 is the plain
   render. With about 38 GB to promise (the root's measure, UNVERIFIED here) no spare can start it. The
   forecast that learns does not help. It needs a free PC, or a render that takes less.
3. **Item 2 is two things of two kinds.** The refusal is small and can land at once. The restoration
   needs a finished picture first (point 6).
4. **The road into the installed Strehl is missing.** S1 has eleven debts "before a package"
   (`s1/README.md`), S2 a list (ledger), P2 a condition that the installed desktop holds its code. None
   is in part 3. P2 cannot be switched on for the owner without it. Item 4 waits for it.
5. **M4 does not wait whole.** By the design its walk follows S1 alone, its pointing P2, its brush S4.
   The walk could be started now.
6. **Item 10** should name only what is left of M2b: the rows from recipes.
7. **Item 7** is right about needing item 3. 58 GB is for 131 planes; the scarab's 182 take 79 GB
   (`round-b.md`). Whether the card holds it is UNVERIFIED there.
8. **Item 8, the three cures in one merge,** is an engine change and owes rule 57 as well. Say so.

## 5. The gaps: three lists by lot

Drawn with a fixed seed (20261227) from 16 records with such a list: the second practice diary, the
kept-recipe review, `qf-scarabglints`.

| List | Items | In part 4, or at work in `tb-masters` | Closed since by a call | Neither |
| --- | --- | --- | --- | --- |
| Practice diary 2 | 5 | 0 | 4 | 1: a master cut to a window |
| Kept-recipe review | 7 (one is no gap) | 2 | 0 | 4: a place cut out of a master; a layer outside a history; the engine with an empty environment; a recipe checked on a made-up stack |
| `qf-scarabglints` | 25 | 14, and one in part | 1 (the net) | 9: numbers 2, 4, 5, 6, 7, 10, 13, 15, 19 |

So 14 of 36 are in neither place. Most are small and named once. **Five were named by two lanes or
more** when read against the other lists, and the page's own rule puts those first:

- **`finish` of an inset place, that cuts for itself.** 4 records: `qf-glintnet` and its review,
  `qf-lostdrawing`, `qf-pitplanes`.
- **From the camera's colours to a master's and back, as a call.** 3: `qf-second`, `qf-scarabglints`,
  `qf-scarabfine`. `judge.py` holds the matrix inside itself (line 476).
- **A place cut out of a master, that `develop` takes as a master.** 3: the kept recipe, its review, the
  second practice diary.
- **Crops with a mask's edge drawn over shots and merges.** 2: `qf-scarabglints`, its review.
- **A stand-in whole master for tests.** 2: the same two.

Two rows of the page were held against the lists: "agents miss calls that exist" (four and two) is
right. A wish that two lanes named, words at the head of a sheet, is built (`sheet(head=)`).

Part 5's figures were counted again. Seven of nine rows are the same to the line; `qf-lostdrawing` and
`qf-curefinals` differ by one and four files, by what is counted as a script. The sentence stands.

## 6. The next six lanes

| Lane | Can its done-line fail? | Against a rule? |
| --- | --- | --- |
| 1 | Yes, all but "carries all that the table names" | **"Shown with the INSTALLED build" cannot be done by a lane:** lanes never start it. Say: read in the code by the lane; the live try by the root, on a copy. "The scarab comes back from its shots" is a whole job: say that the root starts it. |
| 2 | Yes | **Rule 57. And a rule 56 test, below** |
| 3 | Yes, but it misses the 48 GB render | No. It says that the root starts the jobs |
| 4 | In part. "Each condition met" can never pass in a lane: conditions 2, 3, 4 and 8 of round 4 are acts at the owner's desktop | Timings and memory on both, on a quiet PC (rules 51, 53). The copy of a real photograph is the root's to make. |
| 5 | Outline and finder: yes. **The cover has no line at all.** "A line set beforehand" is not set | No |
| 6 | The third line can pass for a wrong reason, below | No. It wants no engine code: say so |

**Lane 2, rule 57.** The rule: before an item's code enters the engine, its gain is shown at native
scale in a finished picture. The kept recipe says of this very gain: "**no**: the two rises differ, but
nobody has shown the difference in a finished picture", and its step K3 builds it "only if it is seen".
Off by default does not lift the rule. The lane may build on its branch. It should not merge before a
finished crop of the mix with one restoration stands beside the crop with two. If nothing is seen, the
owner may still want it for exactness; that is his to say.

**Lane 2, the refusal.** `recipe-tests.rs:67`, `a_recipe_from_the_future_is_kept_and_reported`, asks
under rule 56 that a recipe of format 7 is read and written back equal. A refusal at `recipe.rs:132`,
the place that the page names, breaks that. The mend belongs in the run: `recipe-run.rs:99`, where
today a warning is pushed. Reading keeps; rendering refuses. The page should name that line.

**Lane 1, two facts for the builder.** VERIFIED. A folder inside a stack does not change the stack's
fingerprint: `identity` takes RAW files only (`recipe-run.rs:86`, `render.py:358`). But
`render.py:363`, `listing`, takes every entry with its time. So a folder written while a render reads
that stack makes the render "not kept: the capture changed". The one call must take the turn first.

**Lane 6.** "A wrong plane reads as farther" is also passed by a judge that calls everything farther.
The rules say that a picture drawn more strongly than its shots does read as farther. Add: the right
plane, through the same finish, does not. And say what is new beside `texture(w, w.whole)`, which goes
over a window today, `fold(planes=)`, and the shot through a finish and places by lot, which stand in
the row of `tb-masters`.

**A note for the lane at work on the restoration.** Its brief says that a kept window carries a third
set. The review of `qf-scarabglints` says two, not three: the scarab's windows and the cure's master
share one ("May three windows speak for the rest?"). So the window's own `finish.json` may hold the
cure's restoration, with no render. VERIFIED in the review only; no such file was opened here.

## 7. The kept recipe

**Against the two decisions: true.** A Python recipe that goes with the stack, with all that is needed;
one folder in the capture folder, by one call and nothing else; nobody writes there until it is built.

**Not complete:**

1. **What runs the folder is itself the bench.** The page rests its hope on programs that do not import
   the bench. That is true of the scarab's (MEASURED by search). But `remake` and `render.fold` are the
   bench, and it "changes every day". The folder must also keep what runs it, or name the commit of the
   bench and prove itself against that. Otherwise it goes stale by the road that the owner refused.
2. **Where the old Strehl lies is left open, and three texts differ.** The summary says that it travels
   in the folder. The kept recipe and the brief of the lane at work put it once outside the stacks. A
   stack taken to another PC then arrives without it. It is 35 MB beside tens of GB. I advise inside. The
   search for private names must then pass it over (it holds drive paths, by the kept-recipe review), and
   its hash is checked before it is started.
3. **The chosen picture has no row in the table.** The text says that it is always kept beside.
4. **A stack that is deleted takes the recipe with it.** Say so.
5. **"It keeps the Strehl that made it" reads as if it were so.** The table says that it is missing.

**The program that made the chosen scarab.** Its merge's recipe names program `be80bd6730c1`. A copy
lies in `G:\strehl-work\qf-c27\target\release\strehl.exe` (MEASURED by hash). None was found in the
`bin` folders of G:. That is a build folder, and a clean-up deletes such folders. The pit cure's program
is already lost that way. **Copy it to a safe place today.** Nothing was copied by me.

**The note at the head of the kept recipe: true but for one sentence, and that one matters.** "Steps 1
to 5 of section 5 are not built." Step 3 is the restoration out and in, and lane 2 builds it. Step 2 is
the mix, and `tb-masters` builds it in Python. In its place:

> "Not built: step 1 (one file that the engine runs), step 2 in the engine (the toolbox mixes in
> Python), step 4 and step 5. Step 3, the restoration out and in, is wanted by the Python recipe too. It
> is judged by itself, and by rule 57, in the plan of record."

"Dropped" in part 2 of the plan needs the same: "steps 1, 2, 4 and 5".

## 8. Sentences to change, ready to use

Summary:

1. "Of the 22 steps agreed on 2026-12-24, twelve are on main in part and ten are not begun. None is
   proven whole yet."
2. Add after it: "None of it is in the Strehl you have installed. It works from Python, with a Strehl
   built from the newest source."
3. "render a whole stack from a recipe (on this PC only when its memory is free)"
4. "make one chosen picture (the green scarab) again from its finished merge with no pixel different;
   from its shots is still to come."
5. "Built but switched off, and not in your installed Strehl: undo, hold and layers."
6. "3. whole renders that start on this PC by themselves; the largest kind may still need other programs
   closed;"

Body:

7. S1: strike "`w.why` was wrong at 8 of 9 smooth places in the review." Put: "`w.why` can name a
   blurred plane where the sharp one is missing from the stack." For "tiles (design only)": "tiles (one
   tried by hand; no call)".
8. S4, near it: "`replay(inside=)` on a window; `stack([a, b])`, a mix of two passes as one layer,
   behind P2's setting."
9. M2b: "ON MAIN IN PART: 9e47b18d9. `shelf(w)` and both folders joined, with tests in `test-shelf`.
   Wanting: a row that writes itself from a recipe."
10. M2c: "BEGUN: 9e47b18d9, c42d3bf4a. Signatures, trust, refusal of a forged line or a private path.
    Wanting: the three templates, uses counted by people and subjects, the other plants, a stranger."
11. After M4: "**Without a step of their own, and not begun:** `again=`, `surfaces=2`, `eye`, a `lens`
    taken in, an offer of predicted pictures."
12. Part 3, item 1: "Its proof waits for item 3 and for the three lanes at work."
13. Part 3, item 3: "A plain render with shorter exposures asks for 42 GB, one that reads every shot
    twice for 48. This PC idles at about 38 (the root's measure)."
14. Part 3, new item after 4: "**The road into the installed Strehl:** the debts that S1, S2 and P2 each
    list before a package. P2 cannot be switched on for the owner without it."
15. Part 6, last paragraph: "`recipe-run.rs:99` only warns of another format, and renders. The reader
    of the file keeps such a recipe on purpose (rule 56); the run must refuse it."
16. Part 7: "Lanes 2 to 4 can start at once. Lane 1 can start, and ends after lane 3."
17. Lane 2, done when, add: "a finished crop at native size shows what one restoration does for the mix
    (rule 57), before it merges".
18. Lane 3, done when, add: "for the render of 48 GB it says beforehand, in one line, that this PC
    cannot promise it, and what would".
19. Lane 4, done when: "an independent reader finds met each condition that is code; the acts at the
    owner's desktop (2, 3, 4 and 8 of round 4) are written down for the root".
20. Lane 5, done when, add: "nothing outside a cover's mask has changed, and a fresh reader who is told
    of no cover finds none".
21. Lane 6, done when, add: "and the right plane, through the same finish, does not".

## What was not judged

The order of picture work beside the toolbox. Whether the sizes ("a day", "several lanes") are right.
Steps S6, S7, P3, P6, P7, M3 and M4 were checked only by a search for code. The three lanes at work were
looked at by branch, file names and, for `tb-env`, its list. This PC's idle memory. The suites: tests
were counted, and none was run.

## Commands

From the worktree, with scratch settings folders:

```
python scripts/bench                      and the pages fold, lost, why, finish, render, retouch
python G:/strehl-work/tb-review-plan/count-skips.py test-bench-p1        (and twelve other sets)
git merge-base --is-ancestor <commit> HEAD                               (each commit of the page)
sha256sum of the programs under G:\strehl-work\*\bin and G:\strehl-work\qf-c27\target\release
```

`count-skips.py` loads a set and counts its tests and those that are held back at import. It runs none.

## Two numbers

1. About 52 lines of Python by hand (19 in `count-skips.py`, the rest typed at the prompt to draw the
   lists and to print the ledger's states), against no working call of the bench. Its help was used: the
   first screen, six pages and three searches.
2. About five minutes from the start to the first result that one command repeats (DERIVED from the
   times of the files).

## The look at the mends

Head `f673dc054`, the round `2821e1f69..f673dc054`. No new measuring but one draw by lot and one hash.

**Verdict: SOUND TO BUILD FROM.** One sentence should still change; it holds up no start.

**The points.** All are mended as they were meant: twelve and ten; M2b, M2c, `w.why`, tiles and S4's near
things; the five things without a step; lane 1 after lane 3; 48 GB; the road into the installed Strehl;
M4's walk; rule 57 for the restoration and for the three cures; the refusal in the run and not in the
reader; the acts at the owner's desktop; a line for the cover; the right plane as a control. The table of
the kept recipe has rows for what runs the folder and for the chosen picture. The note at the head of
the kept recipe agrees with lane 2 now. The chosen scarab's program is kept: MEASURED, a copy under
`G:\strehl-work\help-run\bin` has the hash `be80bd6730c1`.

**The gaps.** The author's letters were counted again: 165 items, 46, 9, 3 and 107, and each pair of
numbers in part 4 is right (MEASURED, `draw-gaps.py`). Twenty items were drawn by lot (seed 1227) and
each was read in its list at 4cb728cd0:

- first uses 1.3, 4.2, 5.2; kept recipe 5, its review 2; `qf-glintnet` 10, its review 4;
  `qf-lostdrawing` 8; `qf-pitdiscs` 12, 15; `qf-pitplanes` 2, 3; `qf-scarabfine` 3, 9, its review 3, 5;
  `qf-scarabglints` 8; `qf-second` 4, 6; second studies 7.
- 13 stand in part 4 under a line that fits. 7 are rightly sorted out, for a call does them today or did
  then. One of these is a little generous: `qf-scarabglints` 8, the net *within a mask*. `price` counts
  the net by cell on a window, and the mask has to be laid over that by hand.

**The nine ledger texts.** Each was held word by word against its row on main (4cb728cd0) and against
the code or record. All are true, and none drops a sentence that was there and still holds. The row of
`tb-env` is right while that branch is not merged.

**The summary.** True, plain and complete for a telephone. 19 lines.

**To change** (part 7, lane 5): "no piece of 60 px or more lies over 2 px from the chosen outline, but
those it names". A finder that names every piece passes that. In its place: "no piece of 60 px or more
lies over 2 px from the chosen outline, but those it names; how many it may name is fixed before the
first run".
