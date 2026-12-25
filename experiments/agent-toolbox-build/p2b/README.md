# Build step P2, part b: the desktop on the history file

Lane `tb-build-p2b`. It stands on [part a](../p2a/README.md). Labels: MEASURED, VERIFIED (read in the code),
DERIVED, ARGUED, UNVERIFIED.

## The plan, written before any code

1. **Where part a leaves it.** The model is one, in Rust (`strehl_edit::history`), and the bench asks it through
   `strehl-history`. So slices 1 and 2 are mostly there. What is missing is a proof that the *format* holds without
   that code: a second reader and writer in plain Python, for the test only (`scripts/test-history-file.py`).
2. **"The same picture settings"**, fixed now: the settings that the export reads, as one JSON text with the settings
   file and its four side files in it, byte for byte. In the desktop: those five files, byte for byte.
3. **The setting** is `STREHL_EDIT_HISTORY=on`, read once when the desktop starts. It is not a control and not a
   default (rule 51). Off: no history is opened, begun or written, and undo is today's list of 64.
4. **One thread for each open photograph** does all work on the file, in order: a step, an undo, the save of the
   settings and the line that says so. The window never waits for the disk. An agent's command waits, two seconds at
   most, so that it can be told of a refusal.
5. **A step is the difference to what the window showed.** The thread knows from which steps the shown settings
   were laid (`Say::shown`, new in the model). So a hand's slider never writes over an agent's step that the window
   had not shown yet.
6. **Who changed the file meanwhile** is looked at once a second, by its length and time. What came is shown when
   no hand is at a slider.
7. **The undo order** of the window (view, photo, projects, settings of the render) stays. An agent's step takes no
   turn in it. When that list has no turn left, the keys go on to the file: so they reach further than 64, and past
   a restart.

**Answers to part a's open questions**

- *Who signs the ground key that opening a photograph seeds?* Strehl. In a history that the desktop begins, the key
  is among the settings that it began with, and no undo reaches it, as today. In one that the bench began, it is a
  step signed by Strehl, written just before the first step of a hand. A look alone writes nothing. Once such a step
  is there, taken back or not, the key is not seeded again.
- *A master whose merge steps are baked in?* The settings change and the pixels do not. The row says so, and so does
  the line after an undo: "in the master; the picture changes when the stack is merged again". The desktop has the
  check for depth repairs (`repairs_pending`), and the export goes on writing what the master holds.
- *The list of 64, when the setting is switched on in the middle of work?* It cannot be: the setting is read at the
  start, when that list is empty. What was done before is in the settings that the history begins with. A history
  that is damaged or another photograph's is not used: the settings file is shown, its sentence said, and undo is
  today's list for that photograph.

**Not built here:** layers and their pixels (c), the return screen and cutting a line (h), a step of the merge that
comes back (g), a hold or a limit drawn by hand in the window, a control for the setting, any timing.
