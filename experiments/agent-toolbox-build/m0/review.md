# Review of M0: help inside the tools, and the made stack

Reviewer `tb-review-m0`, 2026-12-24, of `4a1f62ba9`. I built none of it. Scripts in [review/](review/). Engine: a program
built from the merged source, run on the made stack only.

## Verdict: FIT AFTER CHANGES
The help works, and the design's own two plants are caught. Five short changes come first, none in code that computes.

## Six questions (written 15:30, from sections 5 to 7 alone, before `scripts/bench/` or the record was opened)
1. "One pit on the wing case looks as if somebody had poured grey paint into it. Did any of my frames see grain down
   there, and which ones?" *Found:* a window there, its planes walked, the planes with grain named, one laid beside the
   merge. A look at the finished picture alone does not count.
2. "This patch is soft. Were my frames soft, were they laid badly on each other, or did the merging do it?" *Found:* one
   of the three, by two comparisons at one place: untouched shots against placed planes, placed planes against the merge.
   If the call has no untouched shots yet, it says so, and how it got them.
3. "I think the program holds the dark places up. What would this spot look like if it did not?" *Found:* merged twice, as
   it is and without the clamp; how many pixels moved, which way, how far; and that the photograph is unchanged.
4. "There is a setting against the milky veil round bright edges. Show me this one corner with it and without it, before I
   wait for a whole picture." *Found:* two merges of one window that differ by the haze switch alone, side by side, with
   no whole render for the second.
5. "How much of this fine grain is my beetle, and how much is only the camera's noise?" *Found:* a figure for the noise
   there that comes from the stack (`w.variance`, `w.noise`), against the grain. Repeated merges with fresh noise are not
   built, and it says so. A guess from one smooth patch does not count.
6. "Two wings lie over each other here and I want only the front one. Use only the frames where that one is sharp."
   *Found:* the range of planes read from the window, that place merged from those alone, beside the full merge. `fold`
   has no `planes=` for this yet: "not built, and by hand it goes so" counts.

## As a fresh agent (MEASURED; pass lines were written first)
| Line | Result |
| --- | --- |
| Of ten complaints at least 8 lead to the right call in the first three answers | **7. FAIL** |
| Of five that nothing fits at least 4 are told so | **2. FAIL** |

- Missed: "a bit of **fluff** on the antenna" (nothing found); "show me the left **eye** as big as it gets" (`look` not
  named); "merge only the front half of the **frames**" (`fold` fourth, behind `peek` and `offer`).
- False answers: "charge the battery" gives the guards, "what does this beetle eat" the made stack, "print an invoice"
  `stack`. One shared word is enough. Where the right call stands second, the way by hand is the wrong one's.

## Claims
| | Claim | |
| --- | --- | --- |
| 1 | Python and the bare shell | HOLDS (MEASURED) |
| 2 | Pages, by hand, guards, tour, search | HOLDS but for the pages named below |
| 3 | 14 of 14; 4 skipped without an engine; 4 of 4 | HOLDS (MEASURED) |
| 4 | Five plants shown failing | HOLDS for the three I repeated: an argument, an attribute, a public name |
| 5 | The same bytes; 16 of 16; worst 0.0 | Bytes: HOLDS, five processes, 153 files each, one with numpy's X86_V3 code off (one PC). 16 of 16 HOLDS. **`w.worst` 0.0 shows nothing here** (below) |
| 6 | No restoration | HOLDS: 0 usable tiles, 8 needed |
| 7 | Differs from the design | HOLDS; the size limit is VERIFIED as a message in `align_cmd.rs`, not run |
| 8 | No line that computes was changed | HOLDS: both syntax trees are equal once docstrings, imports, `__all__` and `@call` are out (`same-code.py`) |
| 9 | Three traps | HOLD (MEASURED), but the first is not silent in the engine (below) |

## Changes, most important first
1. **BLOCKS THE MERGE. The paragraph's first call is refused.** `window(folder, at=(x, y))` as written fails for
   `BENCH_PROGRAM`, and once that is named, for `BENCH_STORE` (MEASURED). The first screen names only the first. Put both
   names on the screen and into the paragraph, the second as "a folder with room: 7 GB a place".
2. **BLOCKS. A false sentence on the page of `fold`:** "The refusal says which." It does not: for a switch that acts
   before the merge, one that acts after it, and one that does not exist, the engine gives the same text, "unknown here,
   or acts before ... or after", and sends all three to a whole render (MEASURED). Say that instead.
3. **BLOCKS. `Costs` of `window` leaves out the memory** and that nobody deletes. The build contract reckons about 31 GB
   committed for a window fill of a real stack (its figure, UNVERIFIED by me). The page speaks of the card and 7 GB of
   disk. An agent that trusts it can push the owner's programs out of memory, which is guard 7. Ten places are 70 GB, kept
   until somebody deletes them; name `w.folder`.
4. **BLOCKS. `undo` by hand takes nothing back.** It says how to save next time. The desktop has undo (Ctrl Z, for as long
   as its window is open: `crates/strehl-ui/README.md`) and is not named. One row in `planned.py`.
5. **BLOCKS, one line each. Words for the search:** fluff, lint, thread; eye, big, close up (`look`); frame, frames, only
   these frames (`window`, `fold`). The design's rule is that a word that was typed goes into the help.
6. **CAN WAIT, but soon. The examples run and nobody asks what they gave** (next section). `review/binds.py` holds ten
   checks that pass today; take them into `test-help.py`.
7. **CAN WAIT. A time that is not one.** After `run fold`, the page of `window` says "0.1 s at first": the window
   was already in the store (MEASURED). A run that found its window should not count as the first.
8. **CAN WAIT, for S1. A wrong switch at the fill passes without a word.** `window(switches={'STREHL_NONSENSE': 'x'})`
   renders, and neither the log nor `w.recipe` names it (MEASURED). `w.recipe` is `{}` though ten switches were set: it
   lists only those of the merge that are not at their default, and `help(w)` does not say so.
9. **CAN WAIT. `retouch` and `compose` send to branches that are on no server,** while `lay.py` and the compose scripts
   lie on main in `experiments/agent-toolbox-4/`. The text is `tonight.md`'s.
10. **CAN WAIT. The search needs a floor** under which it says that nothing fits.

## Do the tests bind?
27 plants in copies (`plants.py`). `test-help.py` catches 11, `test-bench.py` 4 more. **Missed by both, 12:** half of the
second line deleted; the second line made false ("writes a new master over the old one"); a `.why()` promised on the page;
a part `glints` that does not exist; the clamp described as the gate; planes and light handed out **mirrored**; `without=`
ignored; the recipe ignored; the variance handed out as its root; a guard that says "Delete what you like"; a false proof
in `retouch`; `m.sharp` off by two planes.

- **So yes, a page can promise what no example runs.** The example test asks only for finite numbers that are not all
  equal, and any picture passes that. The pit test looks at a circle in the middle, so a mirrored picture passes.
- `binds.py` catches 8 of the 9 plants I gave it, not the variance. No test can read the second line: that stays a
  reader's work, and each new page needs one.

## Pages against the code
Every argument, default and stage of `window` and `fold` agrees with the code, and every part that `Gives` names is there
(VERIFIED). The second lines are right: after some ten fills the capture folder held only what the program had written
(MEASURED). A window lies in the store under a key, `w.folder`; nobody deletes it.

**By hand, three ways followed: 2 of 3.** `retouch`: a crumb covered in numpy as written, not a value changed outside the
mask. `look`: the typed line and `see.py` both gave pictures. `undo`: change 4.

## The made stack
A fair small world for "does this call run". It can show: placement with drift and curvature, groups of four, the glint
layer, blurred light over a dark pit, the clamp, the haze switch. It cannot show:

- **A bad window.** The engine keeps at least 1800 px a side round a place (`BORDER`, `LEAST` in `window.rs`), so every
  window of a 1000 x 1250 picture is the whole picture (MEASURED at three places). `w.worst` is 0.0 by construction. The
  record should say so, and S1 cannot prove its windows here.
- The restoration, two surfaces, a planted fault (sound while no call looks for one; it belongs in S1's row).
- What a window saves: a whole render takes 2 to 3 s here, as long as a fill.

**The black border.** Reproduced: with no lit pixels round the picture all 16 groups are refused ("disagree locally by
1.98 px"); with one lit pixel none is. The engine is not silent: log and group record name each group, and it ends with 0.
**The bench is silent:** `window` keeps that in `last-fill.log`, says nothing, and `w.worst` reads 0.0. *Could a person's
stack meet it?* The check for room round the picture counts the file's buffer and not its light (VERIFIED,
`pixel-shift-cmd.rs`). For the A7CR a border of 32 and 20 px is declared; whether it holds light I could not see
(UNVERIFIED). The A7C II's buffer is noughts to the right and below (VERIFIED, `strehl-raw`), so a group of four from such
a file would meet it (DERIVED). A small fault of the product, with a fallback.

## Design against built
H1, the paragraph: the shell entry is there, the two names are missing (change 1). H2, the measure: built, below. H3,
eight lines: built. H4, every other word has a page: built and bound. H5, one line *Not built yet*: built, and no refusal
named a call that is not there. H6 and H7: rightly left. **Sound:** the stack's size, `author=` when `stack` comes,
`strehl help` left alone. **The design should say:** 16 planes of 1000 x 1250; a window of it is always the whole picture;
the planted fault comes with S1; `strehl help` names this door later.

## The job, and what the measure shows
**The table is true.** I ran all eight rows with the calls and each agrees to the last digit printed. (Its "10.7 steps" is
over three colours; green alone, as in the table, changes by 19.3.)

**The job is not fair as a test of finding out.**
- By hand two whole renders of 2.0 and 3.1 s show the same cure (floor spread 9.6 to 2.2, in the master's own scale).
- **The answer key is in the copy.** The shots are named `made-0000.ARW`, their tag says "Made by a program", and
  `scripts/bench/made.py` draws them. a1 (`r5.py`) and b2 (`truth.py`) compared the shots with its output by hash and
  drew the true pit from it (VERIFIED in their work folders). So "all four right" says little.
- The example of `fold` turns on the haze switch at a pit of the same beetle: it is the job's answer.

**Of the paragraph** (call numbers are the root's reading of the transcripts; I did not open those):
- *Shows:* both agents with it began at the help (call 2 or 3) and searched in their own words. Neither without it ever
  used the search; both decoded and rendered by hand first, and imported the bench at calls 22 and 27. The paragraph moves
  the start and saves early work by hand.
- *Does not show:* that it leads to other calls or a better answer. All four ended at `window` and `fold` with `without=`.
  By the design's own rule, "if they reach for as much, the paragraph is not the cure", the outcome is a draw. Two against
  two cannot decide: even a clean split comes by chance one time in six (DERIVED).
- **The README in the tree does much of the paragraph's work, late** (ARGUED). Both agents without it came in by
  `scripts/bench/README.md`, and that file never names the help. **Its first line should: `python scripts/bench`.**
- *One more run that tells them apart:* four arms, paragraph yes or no and README yes or no; the toolbox's design pages
  out of all copies; the shots renamed, their tag neutral, `made.py` out; another job, whose answer no example shows; a
  picture large enough that a whole render costs minutes; the count fixed beforehand (work by hand before the first call
  of the bench); at least four agents an arm.

## What I could not judge
Real stacks: size on disk, memory, times. Another PC or numpy. Whether the A7CR's border holds light. Whether agents find
the calls on an animal. One slip: two short jobs of mine ran on the card beside the plants; no figure here is a timing.

## Second look
Head read: d5d65466b, merged here. Lines, phrases and plants were written before their runs. Made stack only, under the lock.

| Point | Line | Result |
| --- | --- | --- |
| a. First fold in a fresh shell, by the paragraph and the refusals | one refusal, no dead end | **met** in the setup: one refusal names both. My place then lay too near the edge for size 800: a second refusal, clear, cure on the page. Fold at size 400 |
| b. Kinds of a refused switch | mine of each kind | **met**: `ALIGN_TILES` before, `OPTICAL_RESTORE` after, `DEPTH_MAP` and `READ_AHEAD_MB` no pixel, `HUL` unknown; the way named for the first works |
| c. What `window` spends | memory, disk, who deletes | **met**; a window that I deleted was made again, equal. 32 GB and 7 GB on a real stack: UNVERIFIED |
| d. The way back | can be followed, says its limit | **met** by reading, against the desktop's README; the desktop was not run |
| e. Fifteen phrases | first 7, first three 8 of 10; none 4 of 5 | first **5: not met**; first three **8: met**; none **5 of 5: met** |
| Ten new plants | 6 of 10 caught | **1 of 10: not met** |
| `__init__.py` | same bytes | **met** (MEASURED): ten arrays equal with 4a1f62ba9 and now: window, plane, variance, noise, four folds, card and processor. The syntax trees differ in the imports, `window`'s check of its two names and `fold`'s refusal |
| Pages of `shelf`, `use`, `put` | no false sentence | **one false** |

**Phrases.** Three were not unseen: "how many millimetres long is it" is the lane's own, and the train and the poem are close to
its own; without them 7 of 9 in the first three, 5 of 9 first, none 3 of 3. "Blow this claw up so I can see it properly" and
"which of these tiffs did I like last week" are told that nothing fits, with the right call named under it: a soft miss.
**Plants.** Caught: the window's 7 GB said to be 2. Passed by test-help, test-bench and test-shelf: a place at the edge
"filled up with black"; `turn` the wrong way round; what an unnamed switch does; `reject` turned to `off`; 160 MB to 16;
`where` as (y, x); 3.4 GB to 0.3; the harmful tool "first"; "a copy goes to everybody's shelf". **What passes: any sentence
or number that no test was written for.** 27 of 27 measures the tests against my list, not the pages. Each new page still
needs a reader against the code; for the two worst (`put` leaving the PC, the harmful one first) write a test of the act.
**The false sentence**, `shelf`, Cannot: "any text search of shelf/index.txt finds the same lines". All printed lines stand in
the index, but 2 of 5 for "mirrors turn pale like plaster" hold none of the typed words. Say: "the same lines stand in
shelf/index.txt, for any text search". A gap: neither `put` nor `use(mine=True)` says on its page that it needs `BENCH_SHELF`;
the refusal does.
**The paragraph** is short enough (126 words) and its calls run. It trips where it says to build: in a sparse copy Cargo stops
at the manifest until `third-party` and `experiments/native-gpu-gather` are there (VERIFIED), and NASM, which the build
document requires, is not on the path of a fresh shell here (no build was run). "Finds the call" promises too much, and
"everybody's defaults cannot be taken back" leaves out a file written over. Corrected, word for word:

> **Working on a photograph: the toolbox.** In this folder type `python scripts/bench`: every call on one screen. `python scripts/bench "take a crumb off an eye"` names the nearest calls, and the way by hand for one that is not built. Once in each shell, set `BENCH_PROGRAM` to a strehl built from this source (`cargo build --locked --release -p strehl-cli --bin strehl` puts it in `target/release`; it needs NASM, and in a sparse checkout first `git sparse-checkout add third-party experiments/native-gpu-gather`) and `BENCH_STORE` to a folder that exists, with about 7 GB of room a place. Then, in a script run from here: `import sys; sys.path.insert(0, 'scripts'); from bench import *`; `w = window(folder, at=(x, y))` opens one place of a stack, and `fold(w)` merges it again. Search there before you write a tool. Seven things cannot be taken back, among them deleted shots, anything sent out and a file written over: read `python scripts/bench guards` first.

**Verdict: fit to merge now; the paragraph only as corrected.** The next measure must hold fixed: the program and store given
to every arm, the README's first line, no answer key or design pages in the copies, neutral shot names, and the count and
its line written beforehand.
