# Build step P2, part b: the desktop on the history file

Lane `tb-build-p2b`. It stands on [part a](../p2a/README.md). Labels: MEASURED, VERIFIED (read in
the code), DERIVED, ARGUED, UNVERIFIED.

**What now works.** A desktop started with `STREHL_EDIT_HISTORY=on` keeps the edits of a photograph in
the same `<name>.strehl-history.jsonl` that the bench reads and adds to. Ctrl+Z takes back the
person's own last edit, from under seventy steps of an agent and after a restart, and never an
agent's. Develop lists the steps with who, what, when and why, and a switch takes one out or puts it
back. An agent's command says whose it is. Without the setting none of this is there. An independent
review found it fit to merge behind its setting; what it asked for before that is
[below](#the-round-after-the-review).

![The steps in Develop](steps.png) ![A damaged history](damaged.png)

Both pictures are of a made photograph with made steps; the times in the first are made too.

**It may merge with the setting off, and must not be switched on yet.** Of the fifth review's findings
R1, R2, R3 and R5 are met; S1, S2 (S3 with them) and S4 of its second read stand before ON, with the
other [open conditions](#owed).

## The plan, written before any code

1. **Where part a leaves it.** The model is one, in Rust (`strehl_edit::history`), and the bench asks
   it through `strehl-history`. So slices 1 and 2 are mostly there. What is missing is a proof that
   the *format* holds without that code: a second reader and writer in plain Python, for the test
   only (`scripts/test-history-file.py`).
2. **"The same picture settings"**, fixed now: the settings that the export reads, as one JSON text
   with the settings file and its four side files in it, byte for byte. In the desktop: those five
   files, byte for byte.
3. **The setting** is `STREHL_EDIT_HISTORY=on`, read once when the desktop starts. It is not a
   control and not a default (rule 51). Off: no history is opened, begun or written, and undo is
   today's list of 64.
4. **One thread for each open photograph** does all work on the file, in order: a step, an undo, the
   save of the settings and the line that says so. The window never waits for the disk. An agent's
   command waits, two seconds at most, so that it can be told of a refusal. (Not since B1, below.)
5. **A step is the difference to what the window showed.** The thread knows from which steps the
   shown settings were laid (`Say::shown`, new in the model). So a hand's slider never writes over
   an agent's step that the window had not shown yet.
6. **Who changed the file meanwhile** is looked at once a second, by its length and time. What came
   is shown when no hand is at a slider.
7. **The undo order** of the window (view, photo, projects, settings of the render) stays. An agent's
   step takes no turn in it. When that list has no turn left, the keys go on to the file: so they
   reach further than 64, and past a restart.

**Answers to part a's open questions**

- *Who signs the ground key that opening a photograph seeds?* Strehl. In a history that the desktop
  begins, the key is among the settings that it began with, and no undo reaches it, as today. In one
  that the bench began, it is a step signed by Strehl, written just before the first step of a hand
  or the first save. A look alone writes nothing. Once such a step is there, taken back or not, the
  key is not seeded again.
- *A master whose merge steps are baked in?* The settings change and the pixels do not. The row says
  "acts in the merge", and so does the line after the switch: "the picture changes when the stack is
  merged again". The export goes on writing what the master holds.
- *The list of 64, when the setting is switched on in the middle of work?* It cannot be: the setting
  is read at the start, when that list is empty. What was done before is in the settings that the
  history begins with. A history that is damaged, a later Strehl's or another photograph's is not
  used: the settings file is shown, the reason said, and the person's undo is today's list for that
  photograph. An agent's undo and export are refused there.

**Not built here:** layers and their pixels (c), the return screen and cutting a line (h), a step of
the merge that comes back (g), a hold or a limit drawn by hand in the window, a control for the
setting, any timing.

## Where it lies

| File | What |
| --- | --- |
| `crates/strehl-edit/src/history.rs` | `Say::shown`, `save_as`, `found_by`, `opened_with`, `next_undo`, `next_redo` |
| `crates/strehl-ui/src/edit-history.rs` | the setting, the thread, what stands, the window's side |
| `crates/strehl-ui/src/app-develop-history.rs` | the list of steps and what the history has to say |
| `crates/strehl-ui/src/app-agent-history.rs` | an agent's command: signed, and told what came of it |
| `scripts/test-history-file.py` | the second reader and writer, in plain Python; `written-before.jsonl` here is its old file |
| `scripts/check-history-smoothness.py` | the timing of rule 51, written and not run; its controls in `scripts/test-check-history-smoothness.py` |
| `exercise.py`, `looks.py` (here) | a running desktop on a made photograph; its pictures |
| `waits.py` (here) | does a frame stand still while another program holds the lock? |

## The slices, each with its test and the input that fails it

**1. Two writers of one file.** MEASURED, `python scripts/test-history-file.py`: 5 tests, all pass.
Rust and Python add in turn (sliders, a region's slider, a cover, an undo, an undo of an undo, a
region taken away, an order), and after each line both give the same settings to the byte. Python
alone writes a file from its first line, and Rust reads it. Four programs, two of each kind, add 25
lines each at the same time: 100 lines, none lost, none doubled. *What fails it:* a line that
Python spoils is refused by Rust by its number, and the reverse; a line of a later Strehl closes the
file to both. The bench's own 27 tests (`scripts/test-history.py`) pass with the same program.

**2. Undo for each author.** MEASURED, `cargo test -p strehl-edit`: part a's tests and five new ones
in `history-window-tests.rs`. MEASURED in the desktop's own window code, `app-edit-history-tests.rs`:

| Check | The input that fails it |
| --- | --- |
| the person's Ctrl+Z takes the exposure from under 70 agent steps; all 70 stand | today's list: after its last undo the exposure is still there |
| an agent's undo takes its own, then says that it has none | the person's step by its number: refused |
| undo of undo gives the value back, by key and by switch | none of its own |
| step 7 of 12 off gives the five files of a run that never had it, byte for byte; on again, those of all twelve | the settings of before step 7, which lack steps 8 to 12 |

**3. The keys on the file.** MEASURED, the same tests: 70 edits, a restart, then 70 undos; a slider
under an agent's step keeps both; lines gone from the end are said, and the window goes back to what
stands; a damaged history is left byte for byte and undo is the list of 64. MEASURED in a running
desktop (`exercise.py`, offscreen, through `scripts/strehl-control.py`): two presses of Ctrl+Z take
the contrast from 12 to 0 and leave the agent's tint at 7. For that the input script of the
screenshots learned to press Ctrl+Z (`"kind": "undo"`).

**4. The list.** `steps.png`. In the Versions tab: a square switch, what, the number, then who, when
and why, or who took it back. Only the rows in view are drawn. MEASURED: a press on the switch, as
the window gets it from a mouse, takes the agent's step back and signs it as the person's.

**5. `author` on the agent's commands.** MEASURED in the running desktop: without one the command is
refused, the answer says how to give one, and nothing is changed; the same command with one is done
and its line carries the name and the reason. New: `why`, `switch_step`, and `history` in the
snapshot. A step that the history refuses (a held place) is the command's error, and the picture
goes back. While steps beyond a limit are on, an agent's export is refused.

**The whole suites**, after the review's round. MEASURED: `strehl-ui` 2173 passed, none
failed, 67 ignored; `strehl-edit` 386 passed, none failed, 5 ignored. Clippy with `-D warnings` and
`cargo fmt --check` are clean for both. The bench's 27 tests and the second reader's 5 pass.

## Setting off: how it was shown

- MEASURED (`off_is_today`): the same three edits and an undo, with the setting off and on. Off:
  the list of 64 holds two and one, no history file, no `history` in the snapshot. The five settings
  files are the same bytes in both. A history that the bench had made beside the photograph is not
  read and not touched.
- MEASURED (`exercise.py`): a running desktop, off: a command without an author is done as today, one
  file is written; the settings file is byte for byte the one written with the setting on.
- MEASURED: every test that was there before passes, and none was changed but for the two new fields
  in requests that tests write out by hand, and the scratch settings file that the tests of Develop
  now name.
- DERIVED: every new path asks `history.on` or `is_open()` first, and the save, the load and the list
  of 64 are the old lines.
- What is different with the setting off: the control interface *accepts* `author` and `why` and
  ignores them, and names `switch_step`, which then says that no history is open.
- MEASURED: the review ran the build that this replaces beside this one, and that was done
  again after the mends, with the review's `desk.py off`: 13 commands give the same settings after
  each, the same settings file, the same PNG and TIFF, and the same names in the snapshot, byte for
  byte. A foreign file under the history's name was not touched.

## Two faults that the checks found, and their cure

- The step in which Strehl signs the ground key carried the settings of the opening, so it took back
  an agent's step made since. It now holds the key and nothing else. *Test:*
  `the_ground_key_of_an_opening_is_strehls_...`; it failed before.
- Two programs at the same moment: the desktop wrote the settings file, and a bench that looked before
  the line that explains it took the file for the work of an older Strehl and made a false step. It
  came once in three runs of `exercise.py`, under load. The file is now written, and read for this,
  under the history's lock (`save_as`, `found_by`). *Test:*
  `a_save_and_a_look_at_the_same_moment_...`, with settings read before the lock as the input that
  fails. An older build takes no lock, so beside one of those it can still happen.

## The brief says, I built

- *One model in Rust and one in Python:* there is one model, in Rust, since part a. The second one is
  in the test only.
- *A line that either side spoils is refused by the other:* a line that no longer reads is. One that
  still reads, with a changed value, is named by its number and used as it stands; that is part a's
  ruling, and Develop shows the sentence.
- *A setting:* an environment switch, not a control, as rule 51 asks before a timing.
- *`undo` of an agent* reaches the photograph's steps only, not the view or the projects.
- When a photograph's history cannot be used, `undo` and `redo` of an agent are refused: the one list
  that is left does not know whose an edit is.

## The round after the review

The review is on `impl/tb-review-p2b`, `888856cde`. Its probes are now tests,
`app-edit-history-review-tests.rs`. MEASURED: all seven tests there failed on the code that was
reviewed, and pass now.

| | What changed | The test, and what it said before |
| --- | --- | --- |
| S1 | the tests of this step give their window its settings file in their own folder | `a_test_reads_no_real_capture_settings`: the path lay under `LOCALAPPDATA` |
| S2 | the smoothness script names scratch settings and a scratch results folder, and does not start when `LOCALAPPDATA` is not set or is the user's own | `test_it_does_not_start_...`: two launches were begun |
| A1 | an agent's step that is set aside is the command's error, with its number and the reason. The line stays in the history, switched off | `r10`: the answer was "applied" |
| A1 | the window shows Strehl's key from the opening on, so its line is no news to who works there: an agent's first command on the key is done | `r9`: nothing was done, and the answer was "applied" |
| A2 | an agent's undo and redo are refused without a history; the person's work as before | `r1`: "applied" |
| A3 | an agent's export is refused when a history is there and is not used | `r2`: it was let through |
| A4 | whether a key stands is asked under the lock (`opened_with`); a key that only the window shows does not go into the hand's next step | `r14`, and `an_opening_lays_nothing_...` in the model |
| A5 | the script reads `p95_ms`, drags Exposure and presses Ctrl+Z while an agent adds a step to the same file every half second, with 10 and with 5,000 lines | `test_both_pairs_run_...`: `KeyError: 'p95'` after the first pair |
| r3 | a step between the loading and the thread is shown | `r3`: the old value |

In A5 a launch in which the history did not work says so and ends the script: in the arm that is on,
each of the six drags must be a step of the person's, with an agent's among them. The first dry run
showed why: the drags ended where the last one had, and six of them were two steps. MEASURED: one dry
run of the whole script in each mode, a debug build beside a running compiler. Every launch worked,
with 10 and with 5,000 lines. **That was no timing**, and nothing follows from its numbers.

The export of an independent view's bundle is not refused by A3: it copies a merge's files and holds no
edits (VERIFIED).

## The second round: fit for a real photograph

In the order of the brief, each a commit with a test that failed before.

### The safety stop, and the script's verdict

- `af77706a0`: under `cfg!(test)` `local_data()` names a folder in the temporary one, so no test of
  the desktop reads the settings of whoever runs it. The other readers of that folder are listed in the
  test `no_test_reaches_the_real_settings_folder`. One of them is `workspace-history.rs`: its
  `default_path()` names `Strehl/projects.json`, the list of the owner's projects, beside which the kept
  edits, the preview caches and the checks of the captures lie. Under test it is `None`, which that test
  now asks for. `output-destination.rs` names the Pictures folder of the user, by name only.
- `e816e95f0`: `check-history-smoothness.py` gives a verdict only when the build against itself is
  quiet, and has the three ways `outside`, `commands` and `leaving`. No timing was taken. The round
  before called a few milliseconds "a hint"; it was the worst of six and says nothing.

### B1: no frame waits for the history

**The line, fixed first:** with another program at the lock for 3 s no frame is longer than 50 ms, and
with the setting off a drag is as it was. The plan:

1. An agent's command runs as before, and what it changed is asked of the photograph's thread.
2. Then the window goes back to what it showed. The step is shown when it stands, as one from the bench.
3. So a hand that drags meanwhile makes the difference to what it saw, and signs nothing of the agent's.
4. The request is kept, and each later frame looks for its answer: done, or refused and why.
5. After 10 s the agent is told that the file is busy. No frame waited with it. What waits is named in
   the snapshot (M7).
6. While one command waits, those that only read are answered. The others keep their order.
7. An export waits in the same way until what stands is in the picture.
8. A photograph that is left is finished by its own thread: the steps, the save, the end.
9. If that cannot save, or an edit in it was refused (M5), the window is told, and keeps the edits as
   after any save that failed.
10. Opening the same photograph again waits for that thread in the loader. Only the end of the program
    waits itself, and then nothing is drawn.

| Check | Before | Now |
| --- | --- | --- |
| `no_frame_waits_for_an_agents_command_and_the_hand_goes_on` | failed | passes |
| `leaving_a_photograph_waits_for_nothing_and_loses_nothing` | failed | passes |
| `waits.py`, commands, the lock held 3 s: the longest frame | 2,017 ms | 17 ms |
| `waits.py`, from one photograph to another, the lock held 3 s | 2,929 ms, in a first form of this | 53 ms |
| the same with nobody at the lock | commands: 71 ms | 13 ms and 47 ms |

MEASURED with a debug build, offscreen, on made photographs. It is a check for a frame that stands
still, and no timing. **One frame of 953 was above the line, at 53 ms**, so `waits.py` ends with 1. It
is the frame that takes in the next photograph: it costs 40 to 50 ms in this debug build with the
setting off too (49.5 ms the longest there), 41 of the 53 in taking in what the loader brings. Whether
an optimised build stays below is owed.
Three more tests hold what the going back could have broken: a refused command
leaves nothing in the hand's next step, two commands keep their order and a region that one makes is
selected when it stands, and edits that cannot be saved after leaving are kept.

### B2: the file grows with the work

**What a `saved` line is for.** A Strehl without a history writes only the settings file. To see what
it changed, the next look has to know what lay there before. `saved` named those steps, after every
save. The window saves after every edit, and each such line parted the ranges of the next one.

**What replaces it.** The next step or undo says it, in one number: `pins: [[n, n]]`, the file held
what stood after line `n`. A line `saved` is written when the photograph is left or the program ends,
and when the window saves while a step of an agent's is not shown yet. And a range runs over lines that
are no steps. So the form keeps its fields, and one of them says more: format 2, in part a's record.

**If the program is stopped** before anything says what was saved: the next look compares the file with
what stood after each of the last moves, back to the line that last spoke of it (64 at most). What
matches was written from here. What does not is another Strehl's change, taken from where it changes
least.

**The line, fixed first:** 800 edits under 300 KB and under 1.2 lines an edit. MEASURED,
`the_file_grows_with_the_work_and_not_with_its_square`, with the save after each edit:

| 800 edits by | Lines | Bytes |
| --- | --- | --- |
| the person | 802 | 213,315 |
| an agent through the bench, saved by the window | 803 | 210,411 |
| both, one in ten taken back | 803 | 203,166 |

Before: 1,601 lines and 3,521,526 bytes for the person's 800, by the same test on the code of before.
In the suite the first two rows make 200 edits, since each edit reads the whole file.

**A build of format 1 at such a file** (part a, and part b as it was merged first). It reads the old
meaning: it takes the file for what the last `saved` line says, and would write the difference down as
another hand's step. So each line that means more says `needs: 2`, which that build checks on every
line, and it refuses: `a newer Strehl wrote line 2`. MEASURED with the program built before this change
(`BENCH_HISTORY_BEFORE`, `ProgramOfBefore` in `scripts/test-history-file.py`): the history of 12 turns
cut after each of its lines, with either state in the settings file that a stop could have left. It
refuses 22 of 24 by name and adds nothing; the other two have one step and no word on the file, and it
reads them right. **What fails it:** the same lines without `needs`: it takes the file for another
hand's work, in silence. A window that has not looked at the file since others were there says `needs:
2` without a number.

**Both writers.** The plain Python of the cross test speaks of the settings file too, and each reads
the other's (`test_a_move_speaks_of_the_settings_file`). `scripts/bench/history.py` asks the Rust
program for all of this and changes nothing. `written-before.jsonl` is a file that part b wrote as it
was merged first, in a running desktop on a made photograph: 45 lines with 91 ranges, read as before.

**Known.** Three things have to come together: this desktop is stopped before it says what it saved,
the installed one is opened next, and there a slider is put back to exactly what stood one step before.
That is taken for an older save, and the step stands. After an orderly end it is found, as before.

### B4: an edit that meets the damage can be taken back

The window keeps what it showed before each of the person's edits until the history has answered it. If
the history closes instead, those become the list of 64, and the window says: "Your edits are saved all
the same. Undo holds those made since, the last 64 of them." What the damaged file holds stays out of
reach: its steps cannot be told from an agent's any more. The test
`an_edit_that_meets_the_damage_can_be_taken_back`: two edits after the damage, two keys take them back,
and the damaged file is not touched. Before, that list was empty.

### The two small ones: the switch and the reason

Pointing at a step gives its whole reason, and says what its switch will do: "Click: step 5 is taken
back. Every other step stays." Pointing at the switch says the same; it lies over the row, and gave
nothing before. The test, with a reason of 160 letters:
`pointing_at_a_step_gives_the_whole_reason_and_what_the_switch_does`.

### Part g, and B3: a photograph merged again keeps its history

**The new master is a step** of the kind `merge`, in one line. It says which picture it made
(`picture_sha256`) and by which recipe (`recipe_sha256`), as step S2's record beside the picture has
them, with that record's marks; `<picture>.made.toml` and `<picture>.recipe.toml` are kept as frozen
copies. It says too which picture lay there before. No path is written. Every earlier step stands, and
the settings are the same.

**Who says that it is the same photograph.** The bench, with `merged_again(S)` in `bench.history`, if
the record beside the picture names this very picture; whoever rendered it knows. Without such a
record only the person, by the button under the notice: "Same photograph, merged again". A held place
refuses an agent here as elsewhere. An open window sees either within a second.

**Its undo** asks for the picture of the merge before it. If a file with the same content lies in the
folder, under any name, the window opens the photograph on that one, with the same settings, and says
which it is. If not, it says: "the master before it, result.tiff of so many bytes, is not in the folder
any more, so the picture stays that of the last merge". An agent's export is then refused, since the
picture is not what the steps say. The answer to a call of the bench says the same.

| The line | The test |
| --- | --- |
| one step more, every earlier one stands; undo shows the old master; an agent's export works again | `a_new_master_is_a_step_and_its_undo_brings_the_old_one_back` |
| the old master is gone, and it is said | `an_undo_says_plainly_that_the_old_master_is_gone` |
| the button, and no agent without a record | `the_person_says_by_a_button_that_it_is_the_same_photograph` |
| merged again while the window is open | `an_open_window_takes_in_the_new_master` |
| an agent takes the merge back and exports at once: the export waits for the old master | `an_export_waits_for_the_master_that_was_asked_for` |
| an earlier master keeps its mark | `an_earlier_master_keeps_its_mark` |
| the bench writes it and `S.history()` shows it | `MergedAgain` in `scripts/test-history.py` |
| three masters under one name | `a_photograph_merged_again_and_again_knows_its_masters` |

**Marks.** The desktop refuses to export a marked picture, by the record beside the photograph's name.
Going back to an earlier master would have asked the record of the newest one, and a mark would have
been lost. Now the file that is shown is asked for its own record, and the merge step for the marks it
kept.

Before: the history was refused, undo was the list of 64, and an agent's export was refused (the
review's r5). All masters and records here are made ones; **no merge was run**.

**In a running desktop** (`exercise.py`, part 5; made pictures, the second 0.4 times as bright). The
open window took the step in by itself. The brightest value of an agent's export was 57 on the new
master and 144 when the merge was taken back; with the old file gone the export was refused in the
words above. An export asked at the moment when the window opens the photograph again may hear
"Workspace changed": the agent looks afresh and asks again, as with every command. The two notices:

![Merged again, and taken back](merged-again.png)

**The row's sentence**, "After a restart a step of the merge comes back too (with S2)": yes, as a step
with its recipe, and with its picture where the file is still there. **Not done:** a master that is gone
is not made again from its frozen recipe, and nothing keeps the old master when a render writes over it.
A render that wants its undo leaves the old one in the folder under another name. A master of another
size than the last is not shown, and a notice says so.

**Known.** The marks of the very first master, made before any merge step, are only in its own record:
if the file is kept and `<picture>.made.toml` is not kept with it, nobody can tell them. The bench
develops the file under the photograph's name, whatever is off; its answers say when the steps ask for
another. Under a limit of the person's a merge counts as not declared, as every step does whose marks
are not words of that list, so an agent exports nothing until the person lifts the limit. With
`master.tiff` in the folder the window reads that one; an earlier master is found among the pictures
by the photograph's own file (`result.tiff` under another name), and is then read itself. What the
person changed while the history was refused becomes one step, "changed in another Strehl".

### The suites, and the setting off once more (MEASURED)

| What | Result |
| --- | --- |
| the desktop, `cargo test --locked -p strehl-ui --bins` | 2,187 passed, 0 failed, 67 ignored |
| the model, `cargo test --locked -p strehl-edit` | 391 passed, 0 failed, 5 ignored in all its programs |
| clippy with `-D warnings` on both, `cargo fmt --check` | clean |
| `test-history.py`, `test-history-file.py` with the programs of both formats | 29 and 8 passed |
| `test-check-history-smoothness.py`, `test-check-smoothness.py`, `test-display-performance.py` | passed |
| `exercise.py`, all five parts | ended 0 |

**Setting off**, the reviewer's `desk.py off`, against the build before part b: after each of 13
commands the same settings; the same files, exports and names in the snapshot, byte for byte; a
foreign history file beside the photograph is left as it was.

**By chance** `workspace_history::evidence_tests::a_run_reopens_with_its_stack_maps_...` failed once
in this round, and not again: its scratch folder is named by the process and the time alone. It is not
of this part, and was left.

## The third round, first part: the second review's nine findings

[review-2.md](review-2.md) has them, with probes. The nine probes failed on the merged code, each by
what it asserts. They are tests now, in `app-edit-history-review-2-tests.rs` unless another file is
named.

| | What was wrong | What holds now | The test |
| --- | --- | --- | --- |
| **M1** | `record` and `tried` wrote a step of the kind `merge`, so an agent could name any file as the master | Kinds that a program acts upon have a call of their own (`OWN_DOOR`); every general call refuses them by name | `no_agent_records_a_merge`, `a_step_of_that_kind_in_other_words`, `test_no_general_call_writes_that_step` |
| **M2** | Such a line, once in a file, was believed | A merge counts only as `merged_again` writes it: it goes on from the picture before, and an agent's has its frozen record that names this picture. Any other changes no picture, and is said | `history-merge-tests.rs` |
| **M3** | Taking a merge back beside a `master.tiff` said that the old master is shown, and developed the new one | The step remembers the linear master too. If the old one is in the folder it is developed; if not, that is said and the export refused | `with_a_linear_master_in_the_folder`, `history-merge-tests.rs` |
| **M4** | Back on the second of three unmarked masters nobody could export | A record without a mark is no mark. The person may export it, and an agent too, unless a limit forbids it | `the_second_of_three_unmarked_masters_can_be_exported`, `a_merge_without_a_mark_has_none` |
| **M5** | An edit that had waited 20 s in vain was gone when the photograph was left | It is kept as after a save that failed, the message says so, and it is there at the next opening, as a step | `left_under_a_lock_that_outlasts_the_wait`, and `..._and_back_later` |
| **M6** | An agent heard "Nothing was changed" of a step that was written a moment later | "The photograph was left before this was answered. The step may still be written" | `the_person_leaves_while_a_command_waits` |
| **M7** | After "busy" nothing showed what was pending, so a second `undo` took two steps back | `history.waiting` in the snapshot names it; until it is done the same author's next command is refused, and says why | `a_command_that_was_told_busy_is_not_done_twice` |
| **M8** | While an export waited, a look waited too, 9.6 s | The export waits in a place of its own; a look is answered under 2 s | `a_look_is_answered_while_an_export_waits` |
| **M9** | A render by hand left a record for `master.tiff` only, and no search led to `merged_again` | `render.fold(..., keep_picture=True)` leaves one for each. The search leads to its page. The first screen has 45 lines, as before | `test_a_render_by_hand_is_known_too`, `test_the_calls_of_a_history_are_found_...` |

The smoothness script now says itself that a regression is repeated once before it is believed.

**Known.** A line that a hand writes into the file with a person's name and right checks passes for a
person's: the file is its person's, and no lock. An edit that is kept (M5) comes back as what the window
showed. So it may take back what another hand did meanwhile on the same slider.

## Part c, the plan, written before any code

1. **The step** has the kind `layer` and one change, `/layers/<n>`: name, the array's hash, before or
   after the curve, strength, marks. So undo, switches, versions, limits and holds work as for a slider.
2. **Its own call from the start:** `History::layer`, door `layer`, bench `layer(S, light, ...)`. It
   reads the array, checks its size and values, and works out how far it reaches. No general call may
   write one, nor a step of settings whose layers differ. A line written otherwise lays nothing.
3. **The array** lies in `<photo>.strehl-history/` under its SHA-256, as frozen files do: tiles of 256,
   only where the mask is above nothing, 16 bits a value, the mask beside them. About 0.36 GB for all.
4. **Settings number 2,** only while a layer is on. The line says `needs: 3`, so each older history
   program refuses by name. The command line of before refuses number 2.
5. **Where it is drawn.** Before the curve: in the neighbourhood stage after the heals. That one stage
   feeds export, tiles, previews, HDR, gain map, Relief (whose key takes the layers in). After it: on
   the display value, in export, tiles, previews. HDR leaves that half out, and the export says so.
6. **Does the black key see it?** The design leaves it open. Yes, as it sees a heal: the owner's ground
   renders black. (I wrote here that a layer before the key cannot light the ground. That was wrong:
   0.02 on pure black came out at 86 of 255. A layer lights it in both places, and the call says so.)
7. **Reading** is done by the photograph's thread and the loader, never by a frame, and outside the
   history's lock. Until then the window shows what it showed.
8. **An array that is gone or changed:** nothing is drawn for it, the window and the snapshot name step
   and reason, and every export is refused until it is back or the step is off.
9. **Marks leave with the picture.** The export itself writes the layers' marks into the file (XMP, and
   the TIFF description), so no way out can forget them; the desktop and `strehl develop` write
   `<picture>.made.toml` beside it. A mark that nobody declared leaves as "not declared".
10. **Setting off:** the desktop refuses number 2 as today, neither exports nor saves. The bench's call
    is refused without `STREHL_EDIT_HISTORY=on`.
11. **An older desktop:** with the stop it refuses. Without it (the installed one) it exports without
    the layers and writes number 1 over them. The history still has them: the next look here keeps them.

| Test | What makes it fail |
| --- | --- |
| off, back, others stand, the same after closing; a forged line lays nothing | round 1's `record` |
| each place in 5 against pixels laid by hand, also small; outside the mask the same bytes | a place without the hook |
| a held place has not moved by a pixel | a reach from the box alone |
| marks on each way out: window, control interface, batch, `strehl develop`, bench | an export of today |
| array gone, changed, another size | drawing what is there |
| format 1 and 2 programs, the command line and the desktop of before | number 1 |
| no frame waits, the lock held, the array large | reading in the frame |

## Part c: a layer with an array

**What now works.** `layer(S, light, inside=..., marks=[...], why=...)` in the bench lays light of an
agent's own over a photograph. It appears in the open window by itself, as a step that is switched
off, on and taken back like a slider's. Every picture that leaves says what the layer did to the light.
As planned above, but for what stands here.

| File | What |
| --- | --- |
| `crates/strehl-edit/src/layers.rs` | the file with the pixels, where it is drawn, the marks |
| `crates/strehl-edit/src/history-layer.rs` | the step: its own call, its reach, what is not laid |
| `crates/strehl-ui/src/edit-history.rs` | the thread that reads the pixels and hands them to the window |
| `crates/strehl-cli/src/recipe-run.rs` | the record beside a picture: `layers = ["drawn"]` |
| `scripts/bench/history.py`, `develop.py` | `layer`, and `develop` with the marks |

**The file** is `STREHL-LAYER 1`, one line of JSON, then the tiles. Two programs write it, Rust and
Python; `test-history.py` reads it with lines of its own, for each way that a photograph can be turned.

**What the design left open, and what was built**

- *Does the black key see a layer?* No, in neither place. **This stood here otherwise and was wrong:**
  it said that a layer before the curve cannot light the ground. It lights it, and more than the same
  number after the curve: 0.02 on pure black comes out at 86 of 255 before the curve and at 5 after it,
  0.3 at 255 and 77 (MEASURED by the third review; `n3_a_layer_lights_black_ground_before_the_curve_too`
  holds the first pair). The bench develops the place with and without the layer, for both, and says
  how many pixels of pure black it lights, or why it could not measure that.
- *Where does the mark go?* Into the file's description, whatever the preset says about descriptions,
  and into `<picture>.made.toml`, in a line of its own: `layers` are words of the history, `marks` are
  those of a recipe. A TIFF's own settings go without the layers, whose pixels nobody has there.
- *The Archive preset* copies the master as it is, so it has no layer. The settings beside it name the
  layers with their marks, and the pixels go along in `<settings>.strehl-history/`. Opened again, they
  become steps signed by Strehl.
- *A page or a picture that `offer` and `ask` put before the person* says the words beside the version's
  name. With `blind=True` one sentence says that not all of them is captured light, and not which.
- *`look(..., quick=True)`* works on a small copy, where a layer does not fit: it leaves them out and
  says so.
- *A new render of the same place* starts without the old one's layers: they were made for its pixels.
- *A picture developed again from a marked one* keeps the words, in the file and beside it. The desktop
  refuses to export it, as it does for a recipe's marks.

**A layer whose pixels are gone, changed or of another size** is named with its step and the reason in
the window and in `history.of_the_layers`. Nothing is drawn for it. No export goes out, from the window,
the command line or the bench, until its file is back or the step is off.

**A line that a hand wrote past the call** lays nothing and is named, if it is not written as the call
writes it: the words of its light too are asked as the call asks them, since the fourth round. A line
that says all that the call would have said, with its checks right, cannot be told from the call's. The
settings of an agent, a preset or a reset neither take a layer out nor bring one in: only its step does.

| Test | Where |
| --- | --- |
| it comes to the open window, off, on, after a restart, taken back; each ends in the same bytes as before | `app-edit-history-layer-tests.rs` |
| the marks on each way out: the window, a batch and an agent's command (one job), `strehl develop` in four formats, the bench in five ways | the same, `develop-cmd-tests.rs`, `test-history.py` |
| drawn where a hand would have laid it: view, small view, PNG, TIFF, AVIF, cut, turned, P3 | `layers-tests.rs` |
| outside the mask, and at strength 0, no byte moves | `layers-tests.rs` |
| gone, changed, another size: said, not drawn, not exported | all three |
| no general call writes one; a forged line lays nothing | `history-layer-tests.rs`, `test-history.py` |
| another program holds the lock: the frames go on | `app-edit-history-layer-tests.rs` |
| a layer of 6 MP comes: no frame reads it. What fails it is its control, the same reading done in the frame | the same |
| programs of format 1 and 2 refuse by name, and no byte moves | `test-history.py` with `BENCH_HISTORY_BEFORE` |
| settings with number 2 while the setting is off: looked at, not saved over, not exported | `app-edit-history-layer-tests.rs` |

**Settings number 2 in an older Strehl**

| Program | What it does at such a photograph |
| --- | --- |
| a desktop with the stop for settings, from before part b (MEASURED, a scratch run) | shows it without edits; says "a newer Strehl wrote it (settings number 2; this one reads number 1)"; refuses an export and a slider; settings and history keep every byte |
| `strehl-history` of format 1 and 2 (MEASURED) | refuses each call: since the fourth round at the settings file, for the field `layers`, else by the line's name; no byte moves |
| the command line of before | refuses number 2 (measured in part a, its section 7) |
| a desktop without the stop, as the installed one | **it exports without the layers and without a word, and its next edit writes number 1 over them** (measured in part a on such a build; the installed one was not started). The history still has them. This build then shows them again, and says in one step what the other one changed (tested: `settings_that_lost_a_layer_do_not_take_it_out`) |

So `layer` refuses in a library where no desktop with the stop has left word: the guard, in the fourth
round below.

**In a running desktop** (`exercise.py`, part 6), on the made photograph:

![A layer in the window](layer.png) ![The same with its file gone](layer-gone.png)

| Step (MEASURED) | The middle of an exported picture | The marks, in the file and beside it |
| --- | --- | --- |
| before | 79, 97, 61 | none |
| `layer` by an agent, outside; the open window has it by itself | 219, 183, 71 | both |
| switched off by a command | 79, 97, 61 | none |
| on again | 219, 183, 71 | both |
| its file taken away | refused, with the step and the reason | |
| its file back; the step taken back from outside, the window open | 79, 97, 61 | none |

The export has a wider colour space than the layer's own numbers, so gold is not 242, 178, 26 there.

### The suites on the final code of the third round (MEASURED)

| What | Result |
| --- | --- |
| the desktop, `-p strehl-ui --bins` | 2,204 passed, 0 failed, 67 ignored |
| the model, `-p strehl-edit` | 416 passed, 0 failed, 5 ignored |
| the command line, `-p strehl-cli --lib` with `recipe`, and with `develop` | 26 and 19 passed |
| clippy with `-D warnings` on the desktop and the model with all their targets | clean |
| `test-history.py`, `test-history-file.py` with the programs of formats 1 and 2 | 36 and 8 passed, none skipped |
| `test-bench-p1.py`, `test-bench.py`, the three suites of the smoothness scripts | passed |
| `test-help.py`, every example run with the program built here | 56 run, 1 failed: it asked for the old words on the page of `develop`. Mended, and passes |
| `exercise.py`, all six parts | ended 0 |

**Setting off** once more, `desk.py off` against the build before part b: the same settings after
each of 13 commands; the same files, exports and names in the snapshot, byte for byte.
Clippy finds eight older things in `strehl-cli`, none in the files of this part. One test
of the model for Relief had a race with its neighbours for a small cache, which more tests made
likelier; it asks again now.

**What a timing must measure,** when one is asked for: the frame in which a layer of the whole picture
arrives (its pixels come from the thread, the tiles are drawn again); a slider's drag with such a layer
on, before and after the curve, against the same with its step off; the wait until it shows, for 24 and
60 MP; an export with and without. From the third review: the frame in which its last copy is freed;
switching it on again, which reads and sums its file once more; the overview's first averaging; Relief
with a layer after the curve, whose field is made anew when that layer is switched; the opening of a
photograph with one; an undo. Memory: a layer of a whole picture of 60 MP holds about 0.48 GB with its
mask, and it is held once for all who show it (DERIVED from the format, 8 bytes a pixel).

**Known.** An export in HDR leaves out layers after the curve. Whoever exports is told, the record
beside the file names them (`layers_left_out`), and the file has the marks only of what is in it. The
window has no slider for a layer's strength. The tab "Layers" there counts the photograph's regions, as
before; an agent's layer stands among the steps, under "Versions". The mark says what the maker
declared; nobody checks the word against the pixels. Two layers of one place lie in the order in which
they were laid, and that order cannot be changed.

## The fourth round: the plan, written before any code

The third review found ten things in part c and four smaller ones (`reviews/round-3.md` on its branch).
Each gets its probe as a test that fails first, and a commit of its own.

- **N1**, `app-agent.rs`, `set_develop`: the layers always come from the photograph, as key areas do.
- **N2**, `history-layer.rs`: the call writes the settings file under the lock of the step: what lay
  there, with the layers that stand, so number 2. An undo and a redo do the same. An open window knows
  such a write by its sum, which the step's line names, and so its next save is not stopped.
- **The guard**, new `library-keeps.rs` in strehl-edit: `strehl-keeps.json` in the library's root says
  the highest settings number that a desktop there keeps. The desktop writes it at its start and at the
  opening of a photograph (then in the root that this lies in), with the setting on only, and never
  lowers it. The call `layer` of `history-door.rs` looks for it from the photograph's folder upwards and
  refuses below 2 or without it. What lies in `BENCH_STORE` is exempt.
- **N3**, `history.py`: both places are measured in the finished picture, before and after the step, so
  with the strength in it; what is not measured is said. The advice goes, the sentences are put right.
- **N4**, `history-merge.rs`: a merge keeps the marks and debts of its own record and those of the
  picture that it replaces, from the record beside that picture where it was kept.
- **N5**, `Line::as_layer`: the reader asks of each word what the call asks.
- **N6**, `that_can_be_had`: a layer whose word is not known is left out by name, as one without pixels.
- **N7**, `app-photo-history.rs`: a version brings no layer; the window says which one is left out.
- **N8**, `export.rs`, `recipe-run.rs`, the window's exports: only the marks of layers that are in the
  file; the answer, the window and the picture's record name the ones that are left out.
- **N9**, `history-read.rs`: another `master.tiff` than the one of the history stops it as another
  photograph does, until a person says that it is the same one merged again.
- **N10**, `export-station.rs`: the picture first; what a refused archive had made goes again.
- **Smaller**: `develop(S)` after `layer(S)` (a test of N2); the page's example runs on a made
  photograph with settings; the base for `after='curve'` is named; `preview` says the marks, and
  `deliver.py`, `crops.py` and `crop_set.py` refuse a photograph with a layer.
- The reviewer's `c1` and `c2` come in as they are. Then `main`, the suites, the hand-back.

### What was built

Each finding has a commit that begins with its number. "Before" is the reviewer's own probe on the code
of the third round, run again here (MEASURED: 11 of its 20 passed, 9 failed). The tests of the desktop
are in `app-edit-history-review-3-tests.rs`, those of the model in `history-layer-tests.rs`.

| Finding | Before | Now | Its test |
| --- | --- | --- | --- |
| N1 | `b1` failed: number 2 was written | the file keeps every byte | `b1` |
| N2 | `develop` and a desktop knew nothing of the layer | the file names it in the same step; a desktop with the setting off stops; an open window saves over it | `n2_*`, `the_settings_file_names_a_layer_in_the_same_step`, `test-history.py` |
| N3 | nothing said before the curve, and a wrong advice | both places measured in the finished picture, with the strength | `n3_*`, `test_the_page_runs_as_written_and_the_ground_is_measured` |
| N4 | `a4`, `a4b` failed: marks and debts lost | the export is refused for both | `a4`, `a4b` |
| N5 | a line by hand laid light marked `captured` | not laid, and named | `a_layer_that_was_put_into_the_file_is_not_laid` |
| N6 | gone at the second look, in silence | named at every look, with the word | `a_layer_of_the_settings_whose_word_is_not_known_is_named` |
| N7 | `b2` wrote number 2, `b3` said nothing | no layer comes; the status names it | `b2`, `b3` |
| N8 | `c4`: nobody told, and the file had the mark | answer, status, record and bench name it; the mark is not in the file | `c4`, `every_file_says_the_marks` |
| N9 | `a3`: developed under the old steps, unsaid | the history stops until the person says that it is the same | `a3` |
| N10 | `c3`: a folder stayed | nothing stays | `c3` |
| `preview`, older scripts | no marks | `preview` says them, the scripts refuse | `s4_*`, `test_the_older_scripts_refuse_a_picture_with_a_layer` |

**The guard, as built.** `library-keeps.rs`. The desktop writes `strehl-keeps.json` with the setting on:
at its start into its output folder, and at the opening of a photograph into that folder if the
photograph lies in it, else into the photograph's own folder. The nearest word above the photograph
counts. A file that does not read says nothing, so the call refuses. A photograph in `BENCH_STORE` is
exempt while no word lies above it that says less.

**What the guard cannot do.** The word says that one desktop that keeps the number has opened the
library, and not that no older one ever will. An older one that is started afterwards on the same
library still writes over a layer; the history has it, and this build shows it again.

**The suites**, all on `0add1d1bb`, the mends with `main` merged (MEASURED, made pictures only):

| Suite | Result |
| --- | --- |
| `strehl-ui --bins`, all | 2219 passed, 67 ignored |
| `strehl-edit`, all | 424 passed, 5 ignored |
| clippy of both, all targets | no warning |
| `test-history.py`, `test-history-file.py` (with a program of format 1) | 39 and 8 passed |
| `test-bench.py`, `-bench-finish`, `-bench-p1` | 22, 9 and 48 passed |
| `test-check-history-smoothness.py`, `-check-smoothness`, `-display-performance` | 11, 13 and 11 passed |
| `test-help.py` in four parts: Pages, Photograph, Examples, Binds | 22, 10, 5 and 19 passed |
| `exercise.py`, a desktop driven from outside | ended with 0 |
| `desk.py off`, against the build before part b | 13 commands: settings, exports, names the same, byte for byte |
| the first screen of the bench | 45 lines |
| `strehl-cli --lib`, filters `recipe`, `develop`, `switches` | 59 passed in one run; see below |

Of `strehl-cli` only those three filters ran, in a copy of the tree. One of `switches` failed there
first: the history's program is in a crate of the engine, and `switches.toml` did not know the setting
that part c reads in it. It is a line under `not-switches` now, in a commit after `0add1d1bb`; the three
were run again with it. `check-defaults.py` knows the setting too, and says 0 undeclared.

**A merge that is taken back has its own marks only if its record was kept** beside the kept copy, as
`<the copy>.made.toml`. The page of `merged_again` says so. Without that record the picture is judged as
every picture without one.

## The fifth round: the plan, written before any code

Parts d and e, on main 2b4da9a51 merged in (`1c4793df9`). The row P2 of the design says of them:
"`layer` ... a second pass laid on the first, and a layer from it". Its pass lines: "Step 7 of 12 is
taken out, and the picture is the same as if it had never been: with the dust step off, the dust shows
again under the curve above it. A saved pile fails that." And: "The mix you like best is made again as
one layer, and the hairs you missed are in it."

| Slice | What it adds | Its test, and the input that fails it |
| --- | --- | --- |
| 1 | A layer carries the debts of renders whose light it brought | A pass with a record that says NOT TIMED. Before: nothing said it |
| 2 | The history knows over which steps a layer was reckoned | The lower step is taken off. Before: nobody says that the layer still shows it |
| 3 | Part d: `layer(S, function, ...)` and `layer(S, again=n)` | Dust, a function over it, dust off. Without `again=` the picture differs: that is the saved pile |
| 4 | `stack([a, b])`, `S.passes`, a measured fit | A planted shift and turn, to 0.1 px; a mirrored picture and plain noise are refused |
| 5 | Part e: `layer(S, picture, detail=...)` | Hairs in one capture only, a pit in the other only. By the mask alone one of the two is lost |
| 6 | Pages, record, suites, the setting off | `desk.py off` against the build before part b |

Two choices. Opening runs no code, and neither does an undo: it says what is out of date, and `again=`
mends it. And `detail='finer'` acts only where `inside=` is above 0, so that `inside=` stays the edge of
every step. The design's sentence, "fine detail comes from the capture that shows more of it", can be
read wider than the mask.

## Part d: a layer made by a function

`layer(S, calm, inside=mirrors, handles={'ceiling': 0.8}, margin=90)` runs the function in the agent's
own Python and keeps its pixels as an array layer. So the settings, the desktop, every export, an undo,
a limit and a hold take it as they take an array, and opening a photograph runs no code.

| Question | Answer |
| --- | --- |
| What it may read | `p`, as in `look(function)`: the light or the finished picture there, with the layers beneath laid in, fields, `p.once`. It is the agent's own program: what that may read and write, it may |
| What it may write | The bench takes the array that it returns, and nothing else |
| It fails half way | Nothing is laid, no file is left, the history has no line. The same for a wrong shape, a value that is no number, and a function that needs more round it than its margin |
| A stranger's function | A tool of the shelf whose text nobody has read here is refused before it runs, in the shelf's own words. There is no question to a person yet: guard 5 of the design ("Trust the author") is not built |
| What the history keeps | The function's text and fingerprint, handles, margin, the numbers of `p.once`, and the steps whose light it read |
| A step beneath it changes | The layer still shows what was. The call that changed it says so, `S.history()` and the window too. `layer(S, again=n)` runs it over what stands now, and after it those that lie over it |
| Marks | Those given, or *not declared*. With them the marks and debts of every layer that it read, and of a picture or another capture that it took from around it |

**A heal stays.** A layer before the curve lies over the heals of Develop, and `p.light` is of before
them. So the call leaves the healed places out of the mask and says how many pixels.

**`look(function)` shows what `layer` lays.** Before this round it ran a function on the bare master and
laid the older layers over it. Now both run it over the layers before the curve.

## Part e: a second pass, and the mix as one layer

`S = stack(['harsh', 'crossed'], name='two lights')` opens two captures as one: S is the first, its
settings and history too, and `S.passes[1]` the other, with its own settings. How the other lies on the
first is measured: phase correlation of the fine structure in blocks, one plain fit of a shift, a
stretch and a turn, and one cubic resampling. It is written into the step with what it leaves over.
Under six blocks that agree, or under half of those with structure, or over 0.5 px left, it is refused.

`layer(S, develop(S.passes[1]), after='curve', inside=mask, detail='finer')` lays the mix as one step:

- `'mask'`: the other picture where the mask lets it.
- `'finer'`: the mask decides the broad light. The layers of 3 to 12 px and under 3 px come each from
  the picture that shows more of it round the place, and from the other one at least as much as the mask
  says. This is the rule of the mend of 2026-12-24 (`mend.py`), without its places drawn by hand.
- `'below'`: the fine detail stays that of the picture beneath.
- With `before='curve'` the other capture's master is laid, and its own settings are not.

![five crops](mix-of-two-captures.jpg)

One place of the made pair at native scale, 300 px wide: the harsh light, the crossed light, the two
with `'mask'`, the two with `'finer'`, and at the right a function layer (light over 0.05 taken down).
The mask is the mirror, and 0.004 on the rest of the animal. With `'mask'` the hairs are missed; with
`'finer'` they are there and the pit at the left stays. Two costs are to be seen. The skin has more
grain with `'finer'`, for the crossed picture is lighter and shows more contrast there. And the bright
rim round the mirror is the crossed skin, for this mask is 4 px larger than the mirror: no call finds
the edge.

**A cover holds.** Under a heal, or a layer that was drawn or added, the other capture is not laid.
`covers=False` lays it, and nothing else does.

**Debts.** A mix marks itself *mixed* and names both captures with their masters' SHA-256. What the
other render owes (`.made.toml` beside its master) goes into the layer: the settings have number 3 then,
the line needs format 4, and the library's word must be 3 (*Allow layers* gives 3). A build that knows
only number 2 would export such a layer and not say NOT TIMED, so it must not read it. A layer without
debts keeps number 2 and format 3. A record that belongs to another picture counts as NOT CLEARED. An
export says all of it in the picture, in its record and in the answer; in HDR a layer after the curve is
left out, by name, and its debts with it.

**Is the owner's favourite of 2026-12-24 possible with it?** Its main step is: one mask over shield and
wing cases, `'finer'`, and a small share on head and legs. ARGUED, from its scripts; no real photograph
was opened here. Still missing for that very picture:

1. A mask for the colour of its own. There head and legs took 75 % of the crossed light and 35 % of its
   colour. Here a hair brings its colour, and all else goes by one mask.
2. The rule for lit bands, where the crossed picture might cut pits and lift less.
3. The soft fit into the screen's colours at the end. Here a value over 1 is cut.
4. The harsh half was a finished picture ("C finished": a light map, a tone, 1.27 % drawn). It comes in
   as layers of its own, and nobody has laid those yet.
5. The later repairs by hand: covers, one outline, the hem. They are layers with an array, each drawn
   anew.
6. Both captures with a settings file saved by Develop, in a library where a person has said
   *Allow layers*.

The fifth review found that before all of these came R2: no function and no mix was laid on a photograph
as a library holds it. That is mended. It adds three:

7. The map was drawn from both pictures on one grid: crossed light where its colour is purer over some
   60 px, and on dark skin. No call hands out the other capture on the grid of S. The way by hand is on
   the page of `layer`: lay it whole, read `develop(S)`, take it off.
8. The crossed half was finished by scripts too: a mask, a light map, a tone.
9. The fine detail had a floor of its own on head and legs, 85 %, beside the 75 % of the broad light.
   Here one mask gives both.

## The fourth review's open points, and two more

### May a layer be laid in this library? (O3, the answer before the code)

**What must be true.** Every copy of Strehl that opens the library, now or later, keeps the layers that
its settings files name, or refuses them. One that does neither exports a picture without the layer,
or writes number 1 over it, and nobody sees it.

**Who can know that.** No program. A desktop that starts knows only of itself. An older one cannot be
asked, and it reads no word that is left for it, for it does not know the file. So the word of round
four, written by any desktop that started once, said something true about the wrong thing. Only a
person knows which copies are installed and used here. So a person says it, once for each library.

**How an older Strehl that comes later finds out.** It does not. What can be had is this. The next time
this build opens the photograph, or the bench asks its history, a layer is on and the settings file has
none. It says so by the layer's name, keeps the layer on, and takes the library's word back with the
reason. Then no agent lays a further layer there, or brings one back by an undo or a redo, until the
person allows it again. What was exported in between lacks the layer; nothing here can reach it, and the
sentence says that.

| Road that stood open | Now |
| --- | --- |
| a start with the setting on writes the word for good | nothing is written by a start or an opening; words of format 1, which such starts wrote, do not count |
| a trial desktop with a scratch library writes into the photograph's own folder | only the root of the window's own library gets the word; for a photograph outside it there is no line in the window, and the call is refused |
| `BENCH_STORE` above a library exempts it | exempt is only a folder with `made-by-the-bench.json`, which the bench writes beside what it drew itself, and only in the store |

**Where it is said.** Develop, Versions, below the steps: *Allow layers*, or *No longer*. It is there
with the setting on only. No command of the control interface does it, and an agent's call is told to
ask. A program that means harm can write the file by hand; this stops a mistake and not an intruder. A
real master that the bench rendered into its own store needs the word too: open that folder as the
library of a window, once.

![The line below the steps, before and after the person's click](allow-layers.png)

### The others

- **O1.** True is: an AVIF with a gain map holds an SDR picture, which has the layer, and an HDR one,
  which has not. So the file carries the marks, and file record, answer and window say *in the SDR
  picture of this file and not in its HDR one* (`layers_only_in_sdr`). A pure HDR file leaves it out, as
  before.
- **O2.** Before every export the settings file is read once more. If it names a layer that is not
  shown, the export is refused with the reason: with the setting off, that this Strehl shows layers
  only with `STREHL_EDIT_HISTORY=on`; with it on, that the window looks once a second. An agent's
  export waits for that look by itself.
- **O4.** `master.tiff` gone: every export is refused while the toned photograph is what is shown, the
  person's too, and the words name the way out.
- **O5.** A refused archive takes away all that it had made, also beside a side file of somebody else,
  which stays. `deliver.py`, `crops.py` and `crop_set.py` refuse `master.tiff` for the settings of any
  photograph beside it. The false sentence on the key is marked above. The page of `layer` says what
  silence about the ground means.
- **`undo` and `keep`** have their pages and search words, as `marks_of` below.

| Point | What failed before (the reviewer's `results-4.txt`) | The test now |
| --- | --- | --- |
| O1 | `r8`: SDR half with the layer, no mark | `r8_*`, `every_file_says_the_marks`, `a_file_for_both_screens_names_the_layer_that_only_its_sdr_picture_has` |
| O2 | `r2`, `r2b`: exported without it, no word | `r2_*`, `r2b_*`, `an_export_is_free_again_once_the_layer_is_gone` |
| O3 | `round-4-guard.py`: store above the library, `LAID` | the same probe refuses all ten; `library_keeps::tests`, `a_start_leaves_no_word_and_a_click_only_in_this_library`, `a_layer_that_an_older_strehl_lost_is_noticed_and_the_word_goes`, `a_library_that_lost_a_layer_takes_no_more_from_an_agent`, `test_the_library_is_asked_before_a_layer_is_laid` |
| O4 | `r9`: an agent's export allowed | `r9_*` |
| O5 | `r10`: files stay; `deliver.py` went on | `r10_*`, `test_a_master_beside_settings_of_another_name_is_refused` |
| `marks_of` | not there | `test_one_call_says_the_marks_of_a_photograph_a_picture_and_a_file` |

### What was done to the light: one call, one answer (for `compose` and for everybody)

`from bench.history import marks_of`. `marks_of(S)` for a photograph, `marks_of(p)` for a picture of
`develop`, `marks_of('a.tiff')` for a finished file. It gives a list of words, each once: what the
layers and the other steps that are on did to the light, and the debts, as NOT TIMED. `.layers` has them
layer by layer, `.owed` in sentences, `.not_in_hdr` and `.unknown` say what an HDR picture lacks and
what nobody says. A caller that puts a photograph on a page prints the list, and prints `.unknown` as
unknown and not as "no mark". **For the author of `compose`:** ask the very picture that is laid on the
page, not the photograph, for the two may differ.

Found on the way: a lost layer was noticed only if a window had saved since the layer was laid. The step
that lays a layer writes the settings file itself, and the look did not count that as a word on the
file. The rule is now the plain one: a layer is on and the file has none, so another program wrote it.

Found on the way: a picture that code made, kept with `name=` and opened in a later session, had lost
the marks and debts of the layers beneath it. It has them now, with *not declared*.

**The first screen was not the same in every session.** It had 45 lines in a new process and 48 once
anything had loaded `history.py`: a layer, an answer to an offer, and in the whole of `test-help.py` an
example. The fault was mine, of the first round: `undo` and `keep` stand there with `@call`, which put
them on the screen whenever the file was loaded. (P5 has no part in it. P1 had met it in `offer.py` and
taken the two out again by hand; that is gone now.) What belongs to a history has its page and its
search words and is never listed on the screen, with the setting on or off.
`test_the_first_screen_is_the_same_in_every_session` loads every file of the bench, in a new process and
in the one that runs; it failed on the code before.

**A program that is older than the bench** was answered with the engine's bare *unexpected argument
'--layers'*. Every call that runs `strehl` or `strehl-history` now names the program, says that it is
older than this bench and what it does not know, and gives the line that builds one
(`test_a_program_older_than_the_bench_is_named_with_the_way_to_a_new_one`, with made programs that lack
it; every other failure keeps its own words).

### A merge while the window is open (found by the review of `qf-testsgreen`, its tenth condition)

After *merged again* a photograph could stay without its history until somebody opened it again. The
window kept the time stamp of the history's file from when it HEARD that another file lies there. What
was written between the reading and the hearing was in that stamp, and so no news. Edits went to the
settings file without a step meanwhile, and *This is the same photograph* was refused as well.

- The thread takes the stamp before it reads and sends it with the answer, when the photograph is opened
  and later. At worst the window reads once more than it needs to.
- The person says what the history knows already: that is no refusal now, and makes no second step.
- Tests: the reviewer's two, which got stuck in 3 of 3 runs on the code before, and the control, as
  `a_window_that_was_blind_meanwhile_follows_the_word_on_a_new_master`,
  `a_word_on_a_new_master_that_comes_during_the_opening_is_followed` and
  `a_window_that_heard_of_the_new_master_follows_the_word_on_it`. For the button
  `the_person_says_what_the_bench_has_said_already`; it was not run on the code before.

**My own false word on it.** `an_export_waits_for_the_master_that_was_asked_for` failed once in the
whole suite of this round and passed 3 of 3 alone, and I took that for the load of the PC. It was this
fault.

### The fifth review's points, and the merge with the practice branch

A picture that code made and that was kept under a name is one class now, `Kept`, with `.settings`. The
marks and debts are read from there. Strehl exports such a file, and code after the curve, from finished
pixels and was not told of the layers in them. So their record was missing beside the file: for a kept
picture since the merge, for running code since part e. Both write it now.

| Point | What was wrong | Now, and the test that failed before |
| --- | --- | --- |
| kept, code | no `.made.toml` beside an export or an offer, though a layer with a debt lay beneath | `test_one_call_says_the_marks_of_a_photograph_a_picture_and_a_file` |
| R1 | `again=` took the old layer off, then the new one and the way back were refused | the library is asked first, with the number that the new layer or the present settings need (a question of its own, *may lay*). If the way back fails all the same, the error names each step that is off and how it comes back. `test_again_asks_the_library_before_it_takes_anything_off`, `test_a_word_for_layers_alone_does_not_take_one_with_debts_again` |
| R2 | `S.master` was compared with `result.tiff`, and Develop opens the `master.tiff` beside it | `test_a_function_and_a_mix_are_laid_as_a_library_holds_a_photograph` |
| R3 | `_on` was two things: the photograph beneath a pass, and a line of the history | `test_the_other_capture_has_its_history_while_it_is_a_pass` |
| R4 | `S.history()` stood in pages and refusals, and what `stack` opens had no such call | it has. `test_the_example_of_every_call_of_a_history_runs` runs the examples of `undo`, `keep`, `marks_of` and `layer` as they stand |
| R5 | `again=` laid the other capture's picture of then | the code follows the page: the picture is made anew from the other capture's settings of now. A kept name, or a picture without its layers, stays that one. `test_a_mix_that_is_run_again_follows_the_other_captures_settings` |
| R6 | light of another capture in an object was not marked *mixed* | objects are followed three deep. `test_light_of_another_capture_that_an_object_holds_is_marked`. The rest is owed, below |
| R9 | a handle of a million numbers went into the history whole | over 2,000 signs it is named by its kind and its length. Found with it: another session ran the function with that name in place of the numbers; now it asks for them. `test_a_long_handle_is_named_in_the_history_and_not_written_there` |
| R10 | complex numbers were laid by their real part | refused. `test_complex_numbers_are_no_light` |

**The rule door (step S3) met this branch in the same places.** A picture says of a merge that was
handed in by which rule it was made, not timed and not cleared. That stands beside the marks and debts
of the layers now, in a kept picture, an offer and every file. A layer made of such a place owes the
same (`test_a_merge_by_a_rule_stays_a_debt_through_a_layer_and_a_kept_name`).

**Found on the way, and not of this branch:** an agent's function with a generator, a lambda or a `def`
inside it ended in a TypeError in `look`, `develop` and `layer`. Mended
(`test_a_function_with_a_function_inside_it_is_read`).

**R5, why the code and not the page.** An agent runs `again=` because something beneath has changed. A
mix that quietly keeps the old half would be the fault that `again=` is there to mend. With `again=`,
`handles=` now changes the handles that it names and leaves the others.

### The suites on the final code of the fifth round (MEASURED)

On the code of 8d1c9aa23, with main 47a538a85 in it. Then main 26a00323d was merged (936150bf3), and on
a new build of that these ran once more, with the same numbers: `strehl-edit`, clippy, `strehl-ui`,
`strehl-cli --lib`, `test-shelf.py`, the whole `test-help.py` and `desk.py off`. The card was shared
with other lanes in every run; **no run had it alone**, and none is a timing.

| Suite | Result |
| --- | --- |
| `strehl-edit`, the library | 256 passed, 0 failed, 4 ignored |
| clippy of `strehl-edit` and `strehl-ui`, all targets | clean |
| `strehl-ui`, all | 2,236 passed, 0 failed, 67 ignored |
| `strehl-cli --lib`, all | 873 passed, 0 failed, 39 ignored |
| `test-history.py`, `test-history-file.py` | 64 and 8 passed |
| `test-bench-compose.py`, `-guards.py`, `test-bench.py`, `test-shelf.py` | 67, 64, 27 and 65 passed |
| `test-bench-m1.py`, `test-bench-p1.py`, `test-bench-rule.py` | 43, 69 and 9 passed |
| `test-bench-finish.py`, `test-studies.py` | 14 and 55, one skipped in each |
| `test-help.py`, the whole file in one process | 63 passed |
| `desk.py off` against the build before part b | 13 commands: settings, files and exports byte for byte the same, and the snapshot's names |
| `exercise.py` on a running desktop | through on an earlier build of this round, **not run again** |
| the tests of a merge while a window is open, three times | 18 of 18 on an earlier build of this round |

**The fourth review's `round-4-desk.py`** (parts a and b two builds earlier, part c one). Part a: with
the setting off, 24 other commands and 7 files are the same as before part b. Part b: no layer is laid
where only a desktop was started. Part c stops as it stands, for it counts on such a start. With the
person's word written first it goes through: a window with the setting off refuses the export of the
photograph that got a layer meanwhile, twice, names the setting, and its next save leaves the settings
file alone.

- `a_pan_shows_prefetched_tiles_at_once_and_develops_only_new_ones` is an unstable test of main and not
  of this branch. Each was run 20 times alone, by turns on one busy card: 2 of 20 failed on this branch
  with main 26a00323d in it, and 3 of 20 on main 26a00323d by itself. Every failure is the same: 5 tiles
  developed where 4 were expected. **Its cause is not known.**
- `finds_what_an_old_put_aside_does_later` and `r1_accept_all_after_use_leaves_nothing_half_held` timed
  out once in an earlier whole run. They passed 3 of 3 alone and in the later whole runs. ARGUED: load.

## Owed

**Before the setting may be ON: what the second read of the fifth round found.** The faults are the
reviewer's, MEASURED there on made photographs; none is mended here. Its text is "Second read of round
5" in `review-p2b-round-5.md`, its probes are in `round-5b-files.py`.

- S1. A function of an agent's that calls a place which a rule made, such as `lambda p: a(p) * .9`,
  tells of that place only while it runs. Its picture, laid through a small mask on a photograph over 8
  million pixels, gives a layer without NOT TIMED and without the rule, and so does the export. Shown
  with that border put lower, not on 60 million pixels. The reviewer's mend: collect the marks when the
  code is made, as its margin is, and ask again after the light is read.
- S2. A function that reads a picture with an owing layer in it passes on *drawn* and not the debt. The
  mend: `read_by` gives the debts back too.
- S3. The same function over a picture that a rule made is refused, with words that help nobody. Nothing
  is lost. It goes with S2.
- S4. `again=` of a picture of the *same* photograph takes the old layer into itself, since R5's mend.
  At full strength its old pixels stay whatever the photograph does. At half strength it changes with
  every call. The mend: leave out the layers that are run again, or refuse.
- Ctrl-C right after the undo of `again=` leaves the layer off, and nobody says so. Rare; the history
  has the step.

**On `main` too, and with the setting off:**

- S5. Where the photograph's own render is NOT TIMED, a file of code *after* the curve gets no record.
  Code before the curve and the plain picture have one.

**Of the fifth review, not mended:**

- R6, the rest. Light that a function reaches through a module, or opens inside itself with `stack()`,
  is marked with neither *mixed* nor NOT TIMED. The page of `layer` says so and says what to do. Nobody
  is told when the other capture's settings change after a mix was laid. Objects are followed three
  deep; slots and what belongs to a class are not.
- R7. *Allow layers* shows no sentence where a folder nearer to the photograph has a word that says no.
- R8. Where a history is damaged after a layer was laid, the window refuses the export with "ask again
  in a moment", and that moment does not come. *Read again* is the way out.

**Before it is ever a default** (B1 to B4 in the review; the words are the reviewer's):

- B1. Done in the second round.
- B2. Done in the second round.
- B3. Done in the second round, but for a render that sends its settings to a new place: `copy_to` is
  not called there.
- B4. Done in the second round.

**The installed build beside this one.** "Neither candidate 26 nor 27 has the stop for settings, so they
write over the file without asking. If the installed one was opened first, its next edit writes its
whole old settings. All that was done here since looks undone, in one step by Strehl. One Ctrl+Z brings
it all back. This window does not notice: it looks at the history file and not at the settings file."

**What the lane of the next candidate tries**, on a made photograph and scratch settings:

1. "Rule 56 in turn: this build on, the installed one, this one. The step by Strehl, all switches, the
   history's bytes. Then both open, the installed one opened first, and Ctrl+Z here."
2. "A photograph merged again in its place, and one rendered to a new place." With a real merge: B3 was
   shown on made masters.
3. "A native window: Ctrl+Z and Ctrl+Y while a text field has the focus, held down, and in the middle
   of a drag."
4. "A drag while an agent sends a command each second, with 10 and with 5,000 lines."
5. "Close the window in the half second after a slider, and look at the file."

**Of the fifth round**

- A program that is stopped in the middle of `again=` leaves a layer off that was on. The history shows
  the undo, and one more undo brings it back.
- A layer that is refused as the first step of a photograph leaves its history begun, with no step in
  it.
- `develop` of the bench does not know that a `master.tiff` is gone; the desktop does.
- The word is taken back once for each loss. The same old settings may lie there for weeks, and a person
  who has looked into it and allows layers again is not overruled by them. Settings that are written
  without the layer once more are a new loss.
- A window that is open does not look at the settings file: it learns that an older Strehl wrote over a
  layer when it opens the photograph again. What it exports meanwhile has the layer, for it shows it.
- The word for a library holds until somebody takes it back. Another window learns of a change when it
  opens the next photograph.
- What a window does after `Allow layers` with a layer of a debt was tried on made photographs only.

**Of part c**

- The strength of a layer as a slider in the window; until then it is laid again with another strength.
- The timing above. No large photograph was tried: the largest here has 6 MP.

**Smaller**

- Rule 51: `scripts/check-history-smoothness.py` on an idle PC, with and without `--list`. Its agent
  works on the file from outside, or sends commands, or goes from one photograph to another.
- Edits kept from a save that failed go to the settings file outside the history; the next look makes
  a step by "Strehl" that changes nothing (the review's r4).
- After "Read again" the old list gets an entry that no undo reaches while a history is open, so the
  undo button can be lit for nothing (ARGUED in the review).
- An agent's step while a hand is at a slider is shown only when the hand lets go (ARGUED: right).

## To run it again

**First set `LOCALAPPDATA`, `APPDATA`, `TEMP`, `TMP` and `STREHL_CACHE_DIR` to scratch folders**, in the
same shell.

```text
export LOCALAPPDATA=<scratch>/local APPDATA=<scratch>/roaming STREHL_CACHE_DIR=<scratch>/cache
export TEMP=<scratch>/tmp TMP=<scratch>/tmp            (make the folders)
cargo build --locked -p strehl-edit --bin strehl-history
cargo build --locked -p strehl-ui --bins
BENCH_HISTORY=<strehl-history> python scripts/test-history-file.py
   (and BENCH_HISTORY_BEFORE=<one of format 1>, built from main 8662729ab)
BENCH_HISTORY=<strehl-history> BENCH_PROGRAM=<strehl> python scripts/test-history.py
cargo test --locked -p strehl-ui --bins -- edit_history
python scripts/test-check-history-smoothness.py --program <strehl-history>
python experiments/agent-toolbox-build/p2b/exercise.py <strehl-ui> <strehl-history> <fresh folder>
python experiments/agent-toolbox-build/p2b/waits.py --exe ... (its first lines say the rest)
```

`exercise.py` gives every program that it starts its own settings, library, catalog and state, all in
the fresh folder. Peak memory of the builds, the whole process tree: 9.2 GB (the desktop's tests).
