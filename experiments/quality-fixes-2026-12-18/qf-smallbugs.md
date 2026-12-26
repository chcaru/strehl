# qf-smallbugs: four small faults that reviews found

> **Status, 2026-12-25: built, author-run, not reviewed.** Branch `impl/qf-smallbugs`, from `2b4da9a51`.

Ledger row `qf-smallbugs-2026-12-25`. Each fault has a record of an earlier review, a test that failed
on the code before, and a mend. No picture changes.

**In short.**

| Fault | What a person met | Now |
| --- | --- | --- |
| 1. Slots for groups that are put together | a render could stand still, with no error | a thread of the shared pool never waits for a slot |
| 2. A bare command with an uncleared switch | a picture that nobody could tell from a cleared one | the marks and debts lie beside it in `<picture>.made.toml` |
| 3. The group check counts the buffer | "disagree locally by 1.98 px": it looked like motion, and asked for the same shots again | "shifted photosites leave the sensor buffer", and no retake |
| 4. `offer` and written days | "24th December 2026" went out with the page | refused, however the day is written |

## 1. Slots that could wait for ever

**Record:** [qf-pitfit-round-4.md](qf-pitfit-round-4.md), "One relative of it, not changed".

Two groups of four shots may be put together at once, and each holds a slot while it runs loops on the
shared pool. A pool's thread that waits for the end of such a loop may begin another group. It then
waits for a slot that lies under it on its own stack, and never wakes. The ledger row says "when a
worker fails". That is not the way in: a slot is given back when its holder panics too (READ, `Drop`).

**Mend.** A thread of the shared pool goes on at once and is counted, over the number if need be. Plain
threads wait as before. The rule was already in `load` of `highlight-fusion.rs`; it is now one function,
`thread_may_wait`, for all three places. A decoder's own pool of one thread may wait too. The first form
of the mend let those go on as well, and then up to 16 decoders could each hold a group (READ).

**Price.** On the two ways that the record names, up to four groups lie in memory at once instead of two
(ARGUED there).

**Test.** `a_pools_thread_never_waits_for_an_assembly_slot` and `a_pools_thread_never_waits_for_a_slot`,
one for each kind of slot. On the code before both fail with "a thread of a shared pool waited for a
slot". Each also builds the standstill in a fixed order, not by chance, and holds that plain threads and
a decoder's own pool still wait, and still wake. The standstill's own line stands behind the first one,
so it was not seen to fail by itself.

## 2. A bare command that left no record

**Record:** `experiments/agent-toolbox-3/recipe/review-3.md`, "The real gap beside it".

**Mend.** `strehl stack` without a recipe writes `<picture>.made.toml` beside the master and the picture
when a switch or an option of the command carries a debt. It holds the same marks and debts as a
recipe's record, and no folder's name.

- An ordinary render leaves no file, as before.
- A render that the desktop starts leaves none for what its own controls send. Without that rule a
  person could not export after moving a slider. The register's word `offered` says what the controls
  send. Two values were missing there and are added: `off` of the ground's tone and of the ground's
  region. A test holds that list to the desktop's.
- The bench's own `render.py` wrote such a file for a master already. It still does, over the engine's.
- **What follows from it:** the desktop refuses to export a marked master, and names `strehl develop`,
  which writes the marks into the picture. That is the owner's rule for marked masters. It now reaches
  masters made by hand.

**Not covered.** `session stack`, and `strehl develop` with an uncleared switch on a master that has no
marks.

**Test.** `a_bare_command_leaves_a_record_of_an_uncleared_switch`,
`a_bare_command_without_a_debt_leaves_nothing`.

## 3. The group check counts the buffer and not the light

**Record:** `experiments/agent-toolbox-build/m0/review.md`, "The black border".

A shifted shot reads one line past the picture's edge. The check asked whether the file has that line,
not whether light fell on it. With a black border the witness then read noughts and called it motion.

**Mend.** The room on a side ends at the first line, among those that the shots read, where one of the
shots has no sample above the black level. The test for room now stands before the tests for light and
motion. All three refuse, so only the words change, and whether a retake is advised.

- **The number of the check stays 4.** With light in the lines that are read, every number of the
  measurement is the one of before, bit for bit; the tests that pin those bits pass unchanged. A stored
  measurement of a group with a dark border keeps its old words until it is measured again.
- **The A7CR is not touched** (DERIVED): its buffer has no line of noughts, MEASURED in
  `docs/proposals/2026-11-a7cr-pixel-shift-streaming-plan.md`.
- **One group could newly be refused:** a dark border on so few tiles that the check let it pass. Its
  edge would have been read from noughts. None is known.

**Test.** `a_border_without_light_is_no_room`: both directions of shift, noughts and the bare black
level, one lit line, a dark line on a side that no shot reads, and a scene without light.

## 4. Days that `offer` let pass

**Record:** `experiments/agent-toolbox-build/m1/README.md`, "Words that go through all the same".

**Mend.** `DATE` in `scripts/bench/loosen.py` knows ordinals, "of" and "the", small and capital letters,
hyphens, slashes and dots, and the year first. A month in small letters must be a whole month's name, so
"3 marks 2000 px apart" stays a question. The same pattern serves `put`, which lists what it left in.

**Still let through, and said so:** a day without its year, a month with its year, a year of two
figures, and another language's months.

**Test.** `ADayInWords`: 29 days, each in three sentences, and 15 questions with numbers in them.

## What was run

All author-run, on made things only. MEASURED unless another word stands there.

**The tests.** With the mends switched off and the new tests in, five Rust tests fail; with them on, all
pass.

| Suite | Before | After |
| --- | --- | --- |
| `strehl-cli` library, 39 ignored each time | 840 passed, 18 failed: these five and 13 | 845 passed, the same 13 failed |
| Device tests that pin the measurement's bits | | 2 of 2 passed |
| `ADayInWords` | the days fail, the questions pass | 2 of 2 passed |
| `test-bench-m1.py`, without a program | | 22 passed, 21 not run |
| `test-shelf.py` | | 64 passed |
| `test-help.py`, without a program | | 2 passed, 53 not run |

The 13 want captures or files that a test may not see here, and fail on main too. What needs a program
in the three Python suites was not run.

**Same bytes.** Main's program (built from `d5ff738c9`, whose crates are those of `2b4da9a51`) against
this branch's, on the small made beetle. SHA-256 of the master and of the picture, card and processor:

| Stack and settings | Card | Processor | Record beside the picture |
| --- | --- | --- | --- |
| as made, the desktop's settings | same | same | none, and none before |
| no light in its border | same | same | none, and none before |
| the same, assembly `exact` | same | same | new |
| as made, haze `relative-contrast` (not cleared) | same | same | new |

With no light in the border main's log says "8 witness pairs misregistered, 8 witness tiles disagree
locally"; now it says "16 shifted photosites leave the sensor". All 16 groups are rebuilt both times.

- The program was built before two last edits: the values of one test, and a name for a type. Neither
  changes what it does (READ). It was not built again.
- Clippy names nothing in the lines of this lane. It stops at the example `build-gatefloor`, which does
  not compile on main either: `StillClipped` is missing from its stand-in for `highlight_fusion` (READ,
  not touched here).
- `scripts/check-defaults.py` fails with one quality switch that is off by default. No default was
  changed here.
- The desktop was not built. Of these files it calls functions whose form has not changed (READ).
- No timing was taken. What the render does more is one look at the border's lines for each group.
