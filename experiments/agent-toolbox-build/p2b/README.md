# Build step P2, part b: the desktop on the history file

Lane `tb-build-p2b`. It stands on [part a](../p2a/README.md). Labels: MEASURED, VERIFIED (read in
the code), DERIVED, ARGUED, UNVERIFIED.

**What now works.** A desktop started with `STREHL_EDIT_HISTORY=on` keeps the edits of a photograph in
the same `<name>.strehl-history.jsonl` that the bench reads and adds to. Ctrl+Z takes back the
person's own last edit, from under seventy steps of an agent and after a restart, and never an
agent's. Develop lists the steps with who, what, when and why, and a switch takes one out or puts it
back. An agent's command says whose it is. Without the setting none of this is there.

![The steps in Develop](steps.png) ![A damaged history](damaged.png)

Both pictures are of a made photograph with made steps; the times in the first are made too.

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
   command waits, two seconds at most, so that it can be told of a refusal.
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
  used: the settings file is shown, the reason said, and undo is today's list for that photograph.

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
| `scripts/test-history-file.py` | the second reader and writer, in plain Python |
| `scripts/check-history-smoothness.py` | the timing of rule 51, written and not run |
| `exercise.py`, `looks.py` (here) | a running desktop on a made photograph; its pictures |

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

**The whole suites.** MEASURED: `strehl-ui` 2166 passed, none failed, 67 ignored; `strehl-edit` 385
passed, none failed, 5 ignored. Clippy with `-D warnings` and `cargo fmt --check` are clean for both.

## Setting off: how it was shown

- MEASURED (`off_is_today`): the same three edits and an undo, with the setting off and on. Off:
  the list of 64 holds two and one, no history file, no `history` in the snapshot. The five settings
  files are the same bytes in both. A history that the bench had made beside the photograph is not
  read and not touched.
- MEASURED (`exercise.py`): a running desktop, off: a command without an author is done as today, one
  file is written; the settings file is byte for byte the one written with the setting on.
- MEASURED: every test that was there before passes, and none was changed but for the two new fields
  in requests that tests write out by hand.
- DERIVED: every new path asks `history.on` or `is_open()` first, and the save, the load and the list
  of 64 are the old lines.
- What is different with the setting off: the control interface *accepts* `author` and `why` and
  ignores them, and names `switch_step`, which then says that no history is open.

Not done: no build of the program that this replaces was run beside it.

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
- When a photograph's history cannot be used, `undo` of an agent is today's: the one list.

## Owed

- Rule 51: `scripts/check-history-smoothness.py`, on an idle PC, on a typical photograph with 200
  steps and with 5000, with and without `--list`. It moves the picture; it does not drag a slider,
  since the input script has no such target in Develop. That is to be looked at by hand.
- Rule 56: the round trip with the installed build, for the next candidate's lane. Try: edit with this
  build and the setting on, close; open with the installed one, change a slider, close; open here
  again. Its change must stand as a step by "Strehl", the earlier steps must still have their
  switches, and the installed build must leave the history file's bytes alone.
- A native window with a real keyboard: the key was pressed inside the program, offscreen.
- An agent's command stops the window's frames while it waits for the file: at most two seconds, and
  only when another program holds the lock.
- A desktop open while an agent works saves after each batch, and each save adds a line: about 20
  lines for 70 steps. UNVERIFIED whether that wants thinning.
- An agent's step while a hand is at a slider is shown only when the hand lets go (ARGUED: right).

## To run it again

```text
cargo build --locked -p strehl-edit --bin strehl-history
cargo build --locked -p strehl-ui --bins
BENCH_HISTORY=<strehl-history> python scripts/test-history-file.py
cargo test --locked -p strehl-ui --bins -- edit_history
python experiments/agent-toolbox-build/p2b/exercise.py <strehl-ui> <strehl-history> <fresh folder>
```

`exercise.py` gives every program that it starts its own settings, library, catalog and state, all in
the fresh folder. Peak memory of the builds, the whole process tree: 9.2 GB (the desktop's tests).
