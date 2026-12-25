# M0: help inside the tools, and the small made stack

Step M0 of [the agent toolbox](../../../docs/proposals/2026-12-agent-toolbox-4.md), after
[help.md](../../../docs/proposals/agent-toolbox-4/help.md) and the review of it. The engine is not touched.
It was [reviewed](#the-review-and-what-came-of-it) and [tried by four fresh agents](#the-measure-and-the-next-one);
this is its text after one round of changes for both.

## What stands

| File | What it is |
| --- | --- |
| `scripts/bench/help.py` | `help`: the one screen, a page of eight lines, the search, the tour, the guards. Its first lines tell the next builder what to write |
| `scripts/bench/__main__.py` | the same from a bare shell: `python scripts/bench`, `python scripts/bench fold`, `python scripts/bench "take a crumb off an eye"`, `python scripts/bench run fold` |
| `scripts/bench/planned.py` | the 14 calls that are not built, a line each, with the way by hand where [tonight.md](../../../docs/proposals/agent-toolbox-4/tonight.md) has none |
| `scripts/bench/made.py` | `made_stack()`: the beetle, drawn and written as a rig writes a capture |
| `scripts/bench/__init__.py` | the prototype's file. Added: two imports, `__all__`, `@call` over `window` and `fold`, their pages as docstrings, and words on what `Window` and `Folded` hold. In the round after the review: `window` asks for its program and its folder in one refusal, and `fold` puts the kind of a refused switch in front of the engine's words. No line that computes was changed |
| `scripts/test-help.py` | holds all of it together: 33 tests, seven of them on what a call *does* against what its page says |
| `scripts/bench/shelf.py` | step M2a's. Here only: its three calls are exported, and two lines on its page say how to reach the module, since `bench.shelf` is now the call |

**For the next builder:** put `@call` over `def`, the name into `__all__`, a page into the docstring, and take
your line out of `planned.py`. Nothing else is wired by hand. The screen, the search, the refusal, the tour
and the tests find it. The ten rules stand at the top of `help.py`.
Then, in `scripts/test-help.py`: your call's name into the list whose `Gives:` is held to what comes out
(`test_the_second_line_is_what_happens`), a question in `Binds` for each number and each promise of the page, and
three wishes in strangers' words into `PHRASES`. And a reader against the code before it merges.

## The checks

"Card": a program built from main's source with the kept window, `BENCH_PROGRAM`, under the PC's lock.

| Check | Result |
| --- | --- |
| `python scripts/test-help.py`, with the engine on the card | PASS, 32 of 33 on the tree merged with main (MEASURED); one waits until the paragraph stands in `AGENTS.md`. Two to seven minutes, by what else runs |
| the same without an engine | PASS, with 12 of the 33 skipped and said so; `Pages` alone takes seconds |
| `test-bench.py`, `test-shelf.py`, `test-history.py` | PASS, 4, 64 and 27 tests; the last with that lane's own `strehl-history` |
| in a copy without `shelf/`, and without the register of switches | PASS: those questions are skipped, the help works, and the first screen says what is missing |
| the first call, typed as the first screen and as the paragraph have it, with their two names and nothing else set | PASS: a window of 800 px and a fold (MEASURED) |
| an argument, an attribute, a public name, a line of a page, a guard | the test FAILS on each, as it must: see [the plants](#the-review-and-what-came-of-it) |
| the made stack, bit for bit | PASS: the same hash in two writes, and with numpy's own fast instructions (X86_V3) switched off, which was read back; the review had five processes equal. One PC, numpy 2.4.4. Another processor or system is UNVERIFIED |
| a second reader's decode of a shot (`rawpy`) against the file's samples | PASS: equal for the two shots that were tried, black 512, white 15360; the struck pixel stands at its place in one shot of four (3537 against 538 to 546) |
| the window's fold against the whole render, `w.worst` | 0.0 on the four-shot and on the single-shot stack, **which proves nothing here** (see the traps); card and processor equal (MEASURED) |
| named places in the finished picture | PASS in the test for the pit and the crumb; scale and shift were fitted to three whole renders, and are true to about a pixel and a half at the corners |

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
  edge every group was refused ("witness tiles disagree locally by 1.98 px") and rebuilt by another path. The numbers
  under it: with four pixels cut off the same shots agree to 0.002 px. The made border now holds light for four pixels.
  *An earlier text of this record said "with no error". That was wrong:* **the engine says it, in its log and in the
  group record, 16 of 16 refused; the bench is silent.** `window` leaves it in `last-fill.log`, and `w.worst` reads 0.0.
  To pass it on is the window lane's. The review found why the engine lets it come so far: its check for room round
  the picture counts the file's buffer and not its light (VERIFIED by the review, `pixel-shift-cmd.rs`). Whether the A7CR's
  declared border of 32 and 20 px holds light is UNVERIFIED. The A7C II's buffer is noughts to the right and below
  (VERIFIED there), so a group of four from it would meet this (DERIVED).
- **`w.worst` 0.0 proves nothing on the made stack.** The engine keeps at least 1800 px a side, and 896 px round a place
  (`LEAST` and `BORDER` in `window.rs`), so every window of a picture of 1000 x 1250 is the whole picture. The
  example of `window` says so, and `m.lacks` too.
- **After `from .shelf import shelf`, `import bench.shelf as S` hands out the call and not the module.** The page of
  `shelf` says what to type; the repository's own scripts already use `importlib.import_module('bench.shelf')`.
- **The register's `merge` is not the engine's "a window can be folded under it".** 86 switches act between the decoding
  and the merged planes; a kept window takes 15. A particle strike, for one, is mended while a frame is decoded, so it
  needs a new window. The refusal's words follow the engine there, and the register for the rest. The glint layer
  stands under `merge` in the register, and the engine counts it as after what a window holds.
- **A place in the first plane is not a place in the picture.** The merge lays the planes on the middle one and cuts
  the edge that not all have, a scale of 1.0445 here: 25 px at the claws. The first draft pointed at the
  wrong spot and looked right.
- The engine will not write over a master that exists. A second run in the same folder ends at once, and the old
  picture still lies there.
- `without='pooled'` cannot run on the card. The refusal says it; the page now says it first.
- The example that a call shows in the search must not be the job of the measure, or the paragraph teaches the test.

## The paragraph for `AGENTS.md`

**The words are the second look's, and the root puts them into `AGENTS.md`; a test holds the two together from then on.** For the day when `window` and `fold` alone are there
([paragraph.txt](measure/paragraph.txt)). The measure used an earlier text, without the two names; its first call was
refused twice.

> **Working on a photograph: the toolbox.** In this folder type `python scripts/bench`: every call on one screen.
> `python scripts/bench "take a crumb off an eye"` names the nearest calls, and the way by hand for one that is not
> built. Once in each shell, set `BENCH_PROGRAM` to a strehl built from this source (`cargo build --locked --release
> -p strehl-cli --bin strehl` puts it in `target/release`; it needs NASM, and in a sparse checkout first `git
> sparse-checkout add third-party experiments/native-gpu-gather`) and `BENCH_STORE` to a folder that exists, with
> about 7 GB of room a place. Then, in a script run from here: `import sys; sys.path.insert(0, 'scripts'); from bench
> import *`; `w = window(folder, at=(x, y))` opens one place of a stack, and `fold(w)` merges it again. Search there
> before you write a tool. Seven things cannot be taken back, among them deleted shots, anything sent out and a file
> written over: read `python scripts/bench guards` first.

When `stack` and `look` run too, the text of [help.md, section 1](../../../docs/proposals/agent-toolbox-4/help.md)
takes its place. A paragraph that names `stack` today would send agents to a call that is not there.

## The review, and what came of it

`review.md` beside this file (on the branch `impl/tb-review-m0` until it is merged), of `4a1f62ba9`, by `tb-review-m0`: fit after changes. Its five blockers and its test are taken in.

| The review asked | Now | Held by |
| --- | --- | --- |
| both names, `BENCH_PROGRAM` and `BENCH_STORE`, said once and together | on the first screen, in the paragraph, in one refusal, and at the head of `scripts/bench/README.md` | `test_one_refusal_names_all_that_a_first_call_needs`, `test_the_first_call_runs_as_the_screen_and_the_paragraph_say` |
| "The refusal says which" was false | the sentence is true: unknown, settled before a window is kept, after the merge, or no pixel at all; read from `switches.toml` | `test_the_refusal_of_a_switch_says_which_kind_it_is`, `test_the_engine_refuses_a_switch_and_the_reader_learns_why` |
| the memory of a fill, and that nobody deletes windows | about 32 GB, 7 GB a place, ten places 70 GB, `w.folder` | `test_the_page_of_window_says_what_it_spends`, against the window lane's own table |
| `undo` by hand | Ctrl Z in the desktop while its window is open, and that today there is no other way back. The first screen says it too | `test_the_way_back_by_hand_is_told_as_it_is` |
| words for the search, and a floor | below | `test_the_search_leads_there_and_says_when_nothing_fits` |
| a time that is not one | a run that found its window kept says so and is not "at first" | read |
| scripts that lie on main | the way by hand of `retouch` and `compose` names their folders on main | `test_a_file_named_for_the_way_by_hand_is_there` |
| a wrong switch at the *fill* passes without a word | **open, for S1**: it is the engine's and `window`'s own | |

**The search.** It says "Nothing here fits" unless a call shares two words with the wish that count (or the wish has only
one). The nearest by a single word follows all the same. A whole phrase as typed counts more. All the ways by hand that lie as near
as the first are shown.

| Phrases | Right call in the first three, before | now | Told that nothing fits, before | now |
| --- | --- | --- | --- | --- |
| the review's fifteen | 7 of 10 | 10 of 10 | 2 of 5 | 5 of 5 |
| typed by the two agents that had the paragraph | 9 of 12 | 12 of 12 | | |
| seventeen of my own, written before the change | 9 of 12 | 9 of 12, then 12 of 12 | 2 of 5 | 5 of 5 |

MEASURED. **The first two rows are no test of the search:** I knew those phrases when I chose the words. The third is: 9 and 5 was its
first answer, before I gave the pages the words that it lacked. New words will miss about one time in four (ARGUED from that row).

**One rule for both searches, for the shelf's next step.** `shelf()` has the same weakness: it always names three. Its entries
carry `.shared`, and "two shared words, or the wish has only one" is all that `help` asks of them: when none passes, `help` says so and
prints no tool. The same two words in `shelf()` itself, before "nearest", would do it. With the five wishes of the review
that nothing fits, and with my five, no tool of the shelf passed (MEASURED).

**The plants.** The review's 27 again, each in a copy, by its own `plants.py`, unchanged (MEASURED):

| | before | now |
| --- | --- | --- |
| caught by `test-help.py` | 11 | 25 |
| caught by it or by `test-bench.py` | 15 | 27 |

The two that `test-bench.py` alone catches are `fold` on the processor by default, and `worst` never measured. For the plants that need
the engine the shots were linked from one drawing by the same `made.py`, to spare the card's queue. **I knew those 27 when I wrote the
tests.** So I made nine new ones: **4 of 9 were caught.** Missed: "Only the card names the winner"; `use` said to ask first; `BENCH_STORE`
called a file (these three are bound since); the sentence on the haze switch turned round, and `w.noise` handed out upside
down (still open). **A false sentence that no
number answers still passes. Each new page needs a reader.**

**The second look**, at `d5d65466b`: fit to merge. The four other blockers held on cases of the reviewer's own, and ten arrays of the
window and its folds are equal to the byte with the code before this round (MEASURED by the review, on the made stack). Its
three small changes are in: the shelf's lines *stand* in `shelf/index.txt`, where a search need not find them by the same words; the pages
of `put` and `use` name `BENCH_SHELF`; the paragraph. What did not hold stands under [Owed](#owed), 6 and 7.

## The measure, and the next one

Four fresh agents, two with the paragraph and two without, on [the job](measure/README.md). MEASURED by the root:

| | with the paragraph | without |
| --- | --- | --- |
| the help first reached, at tool call | 2 and 3 | never the search; the README, by exploring |
| the bench first imported, at tool call | not told to me | 22 and 27; before that both decoded and rendered by hand |
| minutes | 5.3 and 5.8 | 6.8 and 8.4 |
| the answer | right, both | right, both |

**What it shows: the paragraph moves the start.** What it does not show: that the answers get better. **An answer key lay in the
copies:** `made.py`, which draws the shots, and two agents compared shots by hash and drew the true pit from it. The example of
`fold` shows the job's cure. A whole render took three seconds. And two against two cannot decide.

Afterwards the two with the paragraph answered ten questions, nothing run. Both named the right call, or "not built, and by hand",
for all ten. In their words: the first screen lists more calls that are not built than built (it is 14 against 7 now, and falls by
itself); "The program that merges: none named" stopped them; that the haze setting mends no pit floors stood in the design
only (now on the page of `fold`; on the made beetle it does mend one, which that page's example shows); no page told how to tell
grain from noise (now on the page of `window`, and the test holds its two sentences to the made stack's noise).

**Owed: the next measure**, when `stack`, `look`, `window`, `fold` and `shelf` are all on main. The root runs it.

- Paragraph yes or no, by README yes or no: four arms, four agents an arm at least.
- No design pages in the copies, and no generator of the stack; shots under neutral names, with a neutral tag.
- Another job than the pit, whose answer no example shows, on a picture whose whole render costs minutes.
- What is counted is fixed beforehand: work by hand before the first call of the bench.

## Proposal: a made stack larger than a window

Not built. It would let `w.worst`, the cut edges and the addresses be checked without anybody's capture.

- **It need only be longer one way.** 1000 x 2600 px, with a place of 200 px in the middle, keeps 2040 of the 2600 rows
  (DERIVED from `BORDER`, `LEAST` and `STEP`), and so has two cut edges.
- **Files:** 2.1 times the pixels, some 350 MB a pass against 167 MB. **Seconds:** 21 s to write one here, beside whatever else
  ran, so some 45 s; about 4.3 GB of memory against 2.1 (all DERIVED).
- **What makes it dear is not that.** Every hash, every named place and the measured scale of 1.0445 belong to today's
  picture, so it would have to be a second pass beside this one, and each run of the test a minute longer.
- ARGUED: not cheap, and `test-bench.py` with the window lane's own checks on real stacks covers it. It belongs into S1's row, with
  the planted fault.

## Owed

1. The next measure, above.
2. The made stack's hash on a second PC.
3. `scripts/test-help.py` is run by hand, as all tests of this repository are. With every change of the bench it must
   be run once with `BENCH_PROGRAM` set, or neither the examples that merge nor what the pages promise is checked.
4. `window` says nothing when groups of four were refused, or when a switch at the fill does not exist: the window lane's.
5. The paragraph names no `stack`; its next text is due when `stack` and `look` run.
6. **The search as a first answer.** On fifteen new phrases of the reviewer the right call stood among the first three for 8 of 10, and
   "nothing fits" was said for 5 of 5; as *first* answer only 5 of 10. "Blow this claw up so I can see it properly" and "which of these
   tiffs did I like last week" are told that nothing fits, with the right call named under it.
7. **The tests hold what a test was written for, and no more.** Of ten new plants of the reviewer **one** was caught: "any sentence or
   number that no test was written for still passes ... each new page needs a reader against the code". Two of them want a test of
   the act: `put` said to send a copy to everybody's shelf, and the harmful tool said to come first.

**The rule for every later page: a reader against the code before it merges.** He did not write it, and he reads each sentence and each
number of it beside the lines that it speaks of.
